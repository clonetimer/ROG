"""Headless browser acceptance smoke test for the local FOG workbench."""
from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "http://127.0.0.1:8765"
ARTIFACT_DIR = ROOT / "artifacts"


def wait_for_server(process: subprocess.Popen, timeout: float = 30.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"uvicorn exited early with code {process.returncode}")
        try:
            with urllib.request.urlopen(f"{BASE_URL}/api/health", timeout=1) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(0.25)
    raise TimeoutError("ROG workbench server did not become healthy")


def main() -> None:
    ARTIFACT_DIR.mkdir(exist_ok=True)
    env = os.environ.copy()
    env["ROG_WORKBENCH_HOME"] = str(ARTIFACT_DIR / "browser-test-data")
    process = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn",
            "fog_simulation.workbench.api:app",
            "--host", "127.0.0.1", "--port", "8765",
        ],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        wait_for_server(process)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
            page_errors: list[str] = []
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            page.goto(BASE_URL, wait_until="networkidle")
            page.locator("#fogDeviceSvg").wait_for(state="visible")
            page.wait_for_function("() => document.querySelector('#historyStats').textContent.includes('历史')")

            assert page.locator(".device-card").count() == 7
            page.locator('.device-card[data-device="detector"]').click()
            assert "光电探测器" in page.locator("#deviceDescription").inner_text()
            assert page.locator('[data-part="detector"]').evaluate(
                "(node) => node.classList.contains('highlight')"
            )

            page.locator("#realtimeModeBtn").click()
            assert page.locator("#realtimePanel").is_visible()
            page.locator("#duration").fill("0.1")
            page.locator("#omega").fill("0.05")
            page.locator("#noise").fill("0")
            page.locator("#realtimeStart").click()
            page.wait_for_function(
                "() => document.querySelector('#realtimeStatus').textContent === '已完成'",
                timeout=20000,
            )
            assert page.locator("#realtimeProgress").evaluate("(el) => Number(el.value)") == 1
            assert page.locator("#rtOutput").inner_text().endswith("rad/s")
            assert "×" in page.locator("#rtCompute").inner_text()
            assert "ms" in page.locator("#rtCompute").inner_text()
            assert "ms" in page.locator("#rtTransport").inner_text()
            assert "ms" in page.locator("#rtBrowser").inner_text()
            assert int(page.locator("#c1").get_attribute("data-sample-count")) == 1000
            assert page.locator(".device-workbench").get_attribute("data-state") == "complete"
            assert page.locator("#fogDeviceSvg").evaluate("(svg) => svg.animationsPaused()")
            second_run = page.evaluate("""async () => {
                const payload = buildPayload();
                payload.angular_velocity_rad_s = 0.08;
                payload.noise_level = 0.25;
                payload.random_seed = 20261202;
                return await new Promise((resolve, reject) => {
                    const protocol = location.protocol === "https:" ? "wss" : "ws";
                    const socket = new WebSocket(protocol + "://" + location.host + "/ws/realtime");
                    const timeout = setTimeout(() => { socket.close(); reject(new Error("second comparison run timed out")); }, 20000);
                    socket.onopen = () => socket.send(JSON.stringify({simulation: payload, playback_speed: 10}));
                    socket.onmessage = event => {
                        const message = JSON.parse(event.data);
                        if (message.type === "completed") { clearTimeout(timeout); socket.close(); resolve(message.run_id); }
                        if (message.type === "error") { clearTimeout(timeout); socket.close(); reject(new Error(message.detail)); }
                    };
                    socket.onerror = () => { clearTimeout(timeout); reject(new Error("second comparison websocket failed")); };
                });
            }""")
            assert second_run
            page.evaluate("refreshHistory()")
            page.wait_for_function("document.querySelectorAll('#compareRunA option').length >= 3")
            page.locator("#compareRunB").select_option(value=second_run)
            first_run = page.locator("#compareRunA option").nth(1).get_attribute("value")
            if first_run == second_run:
                first_run = page.locator("#compareRunA option").nth(2).get_attribute("value")
            page.locator("#compareRunA").select_option(value=first_run)
            page.locator("#compareRuns").click()
            page.wait_for_function("() => document.querySelector('#compareInfo').textContent.includes('时间戳线性插值对齐')")
            compare_stats = page.locator("#compareStats").inner_text()
            assert "误差 RMS" in compare_stats
            assert "光功率残差 RMS" in compare_stats
            assert "SNR 改善" in compare_stats
            compare_info = page.locator("#compareInfo").inner_text()
            assert "A噪声" in compare_info and "B噪声 0.25" in compare_info
            with page.expect_download() as comparison_download_info:
                page.locator("#compareExportCsv").click()
            comparison_download = comparison_download_info.value
            assert comparison_download.suggested_filename == "rog-two-run-comparison.csv"
            comparison_path = ARTIFACT_DIR / "two-run-comparison.csv"
            comparison_download.save_as(comparison_path)
            comparison_csv = comparison_path.read_text(encoding="utf-8-sig")
            assert "snr_improvement_db" in comparison_csv
            assert "angular_velocity_error_rms_rad_s" in comparison_csv
            assert "noise_level" in comparison_csv and "random_seed" in comparison_csv
            assert "input_angular_velocity_rad_s" in comparison_csv
            assert "0.25" in comparison_csv and "20261202" in comparison_csv
            page.wait_for_function("() => document.querySelector('#historyStats').textContent.includes('DB 完整')")
            history_button = page.locator("#historyList button").first
            assert history_button.count() == 1
            export_link = page.locator("#historyList a").first
            assert export_link.get_attribute("href").endswith("/export.csv")
            with page.expect_download() as download_info:
                export_link.click()
            csv_download = download_info.value
            assert csv_download.suggested_filename.endswith(".csv")
            history_button.click()
            page.wait_for_function("() => document.querySelector('#historyList button')?.dataset.replayLoaded === 'true'")
            assert page.locator("#error").inner_text() == ""
            assert page.locator("#historyWindowControls").is_visible()
            assert "起始时间（秒）" in page.locator("#historyWindowControls").inner_text()
            assert page.locator("#historyWindowSeek").is_visible()
            sample_rate = page.locator("#historyList button").first.evaluate("""async (button) => {
                const response = await fetch('/api/simulations/' + button.dataset.runId + '/summary');
                const summary = await response.json();
                return summary.input.sampling_rate_hz;
            }""")
            page.locator("#historyWindowStart").fill(str(200 / sample_rate))
            page.locator("#historyWindowEnd").fill(str(800 / sample_rate))
            page.locator("#historyWindowLoad").click()
            page.wait_for_function("() => document.querySelector('#historyWindowInfo').textContent.includes('600 个原始采样点')")
            assert page.locator("#samples").inner_text() == "600"
            assert all(token in page.locator("#c1Stats").inner_text() for token in ["min=", "max=", "mean=", "RMS="])
            assert all(token in page.locator("#c3Stats").inner_text() for token in ["min=", "max=", "mean=", "RMS="])
            assert "干涉光功率" in page.locator("#c2Stats").inner_text()
            assert "RMS=" in page.locator("#c2Stats").inner_text()
            stats_math = page.evaluate("summarizeSignal([3, 4])")
            assert stats_math["count"] == 2
            assert stats_math["min"] == 3 and stats_math["max"] == 4
            assert stats_math["mean"] == 3.5
            assert abs(stats_math["rms"] - (12.5 ** 0.5)) < 1e-12
            with page.expect_download() as stats_download_info:
                page.locator("#statsCsvExport").click()
            stats_download = stats_download_info.value
            assert stats_download.suggested_filename.endswith(".csv")
            stats_path = ARTIFACT_DIR / "window-statistics.csv"
            stats_download.save_as(stats_path)
            stats_csv = stats_path.read_text(encoding="utf-8-sig")
            assert "input_angular_velocity" in stats_csv
            assert "demodulated_angular_velocity" in stats_csv
            assert "interference_optical_power" in stats_csv
            stats_header = stats_csv.lstrip("\ufeff").splitlines()[0].split(",")[:7]
            assert stats_header == ["signal", "unit", "sample_count", "min", "max", "mean", "rms"], repr(stats_csv[:240])
            c1_range = page.locator("#c1").evaluate("(canvas) => [canvas.dataset.timeStart, canvas.dataset.timeEnd]")
            c2_range = page.locator("#c2").evaluate("(canvas) => [canvas.dataset.timeStart, canvas.dataset.timeEnd]")
            assert c1_range == c2_range
            assert float(c1_range[1]) > float(c1_range[0])
            assert "角速度（rad/s）" in page.locator(".chart").nth(0).inner_text()
            assert "角速度（rad/s）" in page.locator(".chart").nth(1).inner_text()
            power_chart = page.locator(".chart").nth(2).inner_text()
            assert "光功率（W）" in power_chart
            assert "干涉光功率" in power_chart and "含噪光功率" in power_chart and "滤波光功率" in power_chart
            assert page.locator("#showOptical").is_checked()
            assert page.locator("#showNoisy").is_checked()
            assert page.locator("#showFiltered").is_checked()
            page.locator("#showNoisy").uncheck()
            page.locator("#showFiltered").uncheck()
            page.locator("#showNoisy").check()
            page.locator("#showFiltered").check()
            assert page.locator("#c2AutoY").is_checked()
            page.locator("#c2AutoY").uncheck()
            page.locator("#c2YMin").fill("0")
            page.locator("#c2YMax").fill("0.01")
            page.locator("#c2ApplyY").click()
            manual_bounds = page.locator("#c2").evaluate("(canvas) => [Number(canvas.dataset.yMin), Number(canvas.dataset.yMax)]")
            assert manual_bounds == [0, 0.01]
            page.locator("#c2AutoY").check()
            canvas_box = page.locator("#c1").bounding_box()
            assert canvas_box is not None
            page.locator("#c1").evaluate("""canvas => {
                const rect = canvas.getBoundingClientRect();
                const y = rect.top + rect.height / 2;
                canvas.dispatchEvent(new PointerEvent("pointerdown", {bubbles:true, clientX:rect.left + rect.width * 0.25, clientY:y, pointerId:7, pointerType:"mouse"}));
                canvas.dispatchEvent(new PointerEvent("pointerup", {bubbles:true, clientX:rect.left + rect.width * 0.75, clientY:y, pointerId:7, pointerType:"mouse"}));
            }""")
            page.wait_for_function("() => document.querySelector('#c1').dataset.lastDrag === 'loading'")
            page.wait_for_function("() => document.querySelector('#historyWindowInfo').textContent.includes('个原始采样点') && document.querySelector('#samples').textContent !== '600'")
            dragged_samples = int(page.locator("#samples").inner_text().replace(",", ""))
            assert 0 < dragged_samples < 600
            previous_span = page.evaluate("Number(document.querySelector('#historyWindowEnd').value) - Number(document.querySelector('#historyWindowStart').value)")
            page.locator("#c1").evaluate("""canvas => {
                const rect = canvas.getBoundingClientRect();
                canvas.dispatchEvent(new WheelEvent("wheel", {bubbles:true, cancelable:true, deltaY:-120, clientX:rect.left + rect.width / 2, clientY:rect.top + rect.height / 2}));
            }""")
            wheel_span = float(page.locator("#c1").get_attribute("data-last-wheel-span"))
            assert wheel_span < previous_span
            assert page.locator("#c1").get_attribute("data-last-wheel") == "zoom-in"
            page.wait_for_function(
                "(previous) => Number(document.querySelector('#samples').textContent.replaceAll(',', '')) < previous",
                arg=dragged_samples,
                timeout=5000,
            )
            page.locator("#c1").dispatch_event("dblclick")
            page.wait_for_function(
                "() => document.querySelector('#samples').textContent.replaceAll(',', '') === '1000'",
                timeout=5000,
            )
            downsample_check = page.evaluate("""() => {
                const source = Array.from({length: 100000}, (_, i) => Math.sin(i / 31));
                source[54321] = 9;
                const reduced = downsampleMinMax(source, 1200);
                return {length: reduced.length, hasPeak: reduced.includes(9)};
            }""")
            assert downsample_check["length"] <= 1200
            assert downsample_check["hasPeak"] is True

            # Verify UI-level pause/resume freezes simulated time, then stop
            # without creating an extra completed history record.
            before_count = page.evaluate("fetch('/api/simulations').then(r => r.json()).then(d => d.items.length)")
            page.locator("#duration").fill("0.4")
            page.locator("#playbackSpeed").select_option("0.5")
            page.locator("#realtimeStart").click()
            page.wait_for_function(
                "() => Number(document.querySelector('#realtimeProgress').value) > 0",
                timeout=10000,
            )
            page.locator("#realtimePause").click()
            page.wait_for_function(
                "() => document.querySelector('#realtimeStatus').textContent === '已暂停'",
                timeout=5000,
            )
            frozen_time = page.locator("#rtTime").inner_text()
            page.wait_for_timeout(250)
            assert page.locator("#rtTime").inner_text() == frozen_time
            assert page.locator("#fogDeviceSvg").evaluate("(svg) => svg.animationsPaused()")
            page.locator("#realtimeResume").click()
            page.wait_for_function(
                "() => document.querySelector('#realtimeStatus').textContent === '运行中'",
                timeout=5000,
            )
            page.wait_for_function(
                "(previous) => document.querySelector('#rtTime').textContent !== previous",
                arg=frozen_time,
                timeout=5000,
            )
            page.locator("#realtimeStop").click()
            page.wait_for_function(
                "() => document.querySelector('#realtimeStatus').textContent === '已停止'",
                timeout=5000,
            )
            after_count = page.evaluate("fetch('/api/simulations').then(r => r.json()).then(d => d.items.length)")
            assert after_count == before_count
            assert not page_errors, f"browser JavaScript errors: {page_errors}"

            page.screenshot(path=str(ARTIFACT_DIR / "rog-workbench-browser.png"), full_page=True)
            browser.close()
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


if __name__ == "__main__":
    main()
