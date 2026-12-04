const get = id => document.getElementById(id);
const form = get("configuration");
const cursor = get("cursor");
const status = get("status");
const plots = document.querySelector(".plots");
const narrow = matchMedia("(max-width: 860px)");
const colors = {reference: "#85caf6", estimate: "#a4e0b5", cursor: "#efbf76"};
const margin = {left: 53, right: 10, top: 12, bottom: 27};
const format = value => Number(value.toPrecision(5)).toString();
let result;
let overview;
let drawing;

function draw(canvas, series, interval, window) {
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!width || !height) return;
    const resolution = globalThis.devicePixelRatio || 1;
    const bitmapWidth = Math.round(width * resolution);
    const bitmapHeight = Math.round(height * resolution);
    if (canvas.width !== bitmapWidth || canvas.height !== bitmapHeight) {
        canvas.width = bitmapWidth;
        canvas.height = bitmapHeight;
    }
    const ctx = canvas.getContext("2d");
    ctx.setTransform(resolution, 0, 0, resolution, 0, 0);
    ctx.clearRect(0, 0, width, height);
    const {left, top} = margin;
    const right = width - margin.right;
    const bottom = height - margin.bottom;
    let min = Infinity;
    let max = -Infinity;
    for (const line of series) {
        for (const value of line.values) {
            min = Math.min(min, value);
            max = Math.max(max, value);
        }
    }
    const pad = (max - min) * .09 || Math.max(Math.abs(max) * .08, 1e-8);
    min -= pad;
    max += pad;
    const [start, end] = interval;
    const x = time => left + (right - left) * (time - start) / (end - start || 1);
    const y = value => bottom - (bottom - top) * (value - min) / (max - min);
    ctx.fillStyle = "#efbf7625";
    ctx.fillRect(x(window.start_s), top, Math.min(right, x(window.end_s)) - x(window.start_s), bottom - top);
    ctx.font = '11px "Segoe UI", sans-serif';
    ctx.fillStyle = "#acc2d2";
    ctx.strokeStyle = "#355066";
    ctx.textAlign = "right";
    const ySteps = height > 155 ? 4 : 3;
    for (let row = 0; row <= ySteps; row++) {
        const value = max - (max - min) * row / ySteps;
        const line = y(value);
        ctx.beginPath();
        ctx.moveTo(left, line);
        ctx.lineTo(right, line);
        ctx.stroke();
        const tick = Math.abs(value) < (max - min) * 1e-9 ? 0 : Number(value.toPrecision(3));
        ctx.fillText(String(tick), left - 6, line + 4);
    }
    const xSteps = width > 450 ? 4 : 2;
    for (let column = 0; column <= xSteps; column++) {
        const time = start + (end - start) * column / xSteps;
        const position = x(time);
        ctx.textAlign = column === 0 ? "left" : column === xSteps ? "right" : "center";
        ctx.fillText(format(time * 1000) + (column === xSteps ? " ms" : ""), position, height - 7);
    }
    for (const line of series) {
        ctx.strokeStyle = line.color;
        ctx.lineWidth = line.dashed ? 2 : 1.5;
        ctx.setLineDash(line.dashed ? [5, 3] : []);
        ctx.beginPath();
        const stride = Math.max(1, Math.floor(line.values.length / (width * 2)));
        ctx.moveTo(x(line.time[0]), y(line.values[0]));
        for (let i = stride; i < line.values.length; i += stride) ctx.lineTo(x(line.time[i]), y(line.values[i]));
        ctx.lineTo(x(line.time.at(-1)), y(line.values.at(-1)));
        ctx.stroke();
        if (line.values.length === 1) {
            ctx.fillStyle = line.color;
            ctx.fillRect(x(line.time[0]) - 2, y(line.values[0]) - 2, 4, 4);
        }
    }
    ctx.setLineDash([]);
    ctx.strokeStyle = colors.cursor;
    ctx.beginPath();
    ctx.moveTo(x(window.time_s), top);
    ctx.lineTo(x(window.time_s), bottom);
    ctx.stroke();
    canvas.dataset.window = cursor.value;
}

function values(id, rows) {
    get(id).replaceChildren(...rows.map(([label, reading]) => {
        const group = document.createElement("div");
        const name = document.createElement("dt");
        const value = document.createElement("dd");
        name.textContent = label;
        value.textContent = reading;
        group.append(name, value);
        return group;
    }));
}

function buildOverview(data) {
    const signals = data.signals;
    const reference = series => ({time: signals.time_s, values: series, color: colors.reference});
    const estimate = series => ({time: signals.demodulation_time_s, values: series, color: colors.estimate, dashed: true});
    return {
        interval: [signals.time_s[0], data.input.sample_count / data.input.sampling_rate_hz],
        omega: [reference(signals.angular_velocity_rad_s), estimate(signals.estimated_angular_velocity_rad_s)],
        phase: [
            reference(signals.angular_velocity_rad_s.map(value => value * data.input.scale_factor_rad_per_rad_s)),
            estimate(data.windows.map(item => item.estimated_phase_rad)),
        ],
        power: signals.noisy_power_w.map(value => value * 1000),
    };
}

function renderPlots() {
    if (!result) return;
    const window = result.windows[Number(cursor.value)];
    draw(get("omega"), overview.omega, overview.interval, window);
    draw(get("phase"), overview.phase, overview.interval, window);
    const from = Math.round(window.start_s * result.input.sampling_rate_hz);
    const to = Math.round(window.end_s * result.input.sampling_rate_hz);
    const power = overview.power.slice(from, to);
    draw(get("power"), [{time: result.signals.time_s.slice(from, to), values: power, color: colors.reference}],
        [window.start_s, window.end_s], window);
    let minimum = Infinity;
    let maximum = -Infinity;
    for (const sample of power) {
        minimum = Math.min(minimum, sample);
        maximum = Math.max(maximum, sample);
    }
    values("powerValues", [["最小值", format(minimum)], ["最大值", format(maximum)], ["采样数", String(power.length)]]);
}

function schedulePlots() {
    if (drawing != null) return;
    drawing = requestAnimationFrame(() => {
        drawing = null;
        renderPlots();
    });
}

function seek(index) {
    if (!result) return;
    index = Math.max(0, Math.min(result.windows.length - 1, index));
    const window = result.windows[index];
    cursor.value = String(index);
    cursor.setAttribute("aria-valuetext", `第 ${index + 1} 窗，${format(window.time_s * 1000)} 毫秒`);
    get("windowIndex").textContent = `${index + 1} / ${result.windows.length}`;
    get("previous").disabled = index === 0;
    get("next").disabled = index === result.windows.length - 1;
    const ambiguous = window.quality === "outside_principal_range";
    const message = ambiguous ? "相位超出主值范围，解调有歧义" : "相位在主值范围内";
    get("quality").dataset.warning = String(ambiguous || window.crosses_step);
    get("quality").textContent = window.crosses_step ? message + "，本窗跨越阶跃" : message;
    const timings = [
        `窗范围 ${format(window.start_s * 1000)}–${format(window.end_s * 1000)} ms`,
        `窗中心 ${format(window.time_s * 1000)} ms`, `出值 ${format(window.available_s * 1000)} ms`,
    ];
    get("windowTiming").replaceChildren(...timings.map(timing => {
        const span = document.createElement("span");
        span.textContent = timing;
        return span;
    }));
    const reference = window.reference_angular_velocity_rad_s;
    const estimate = window.estimated_angular_velocity_rad_s;
    const difference = estimate - reference;
    const rounding = 2 * Number.EPSILON * Math.max(Math.abs(reference), Math.abs(estimate));
    values("omegaValues", [
        ["输入参考", format(reference)],
        ["解调估计", format(estimate)],
        ["估计减参考", Math.abs(difference) <= rounding ? "0" : format(difference)],
    ]);
    values("phaseValues", [
        ["输入参考", format(window.reference_phase_rad)], ["解调估计", format(window.estimated_phase_rad)],
        ["主值范围", "±" + format(result.input.phase_limit_rad)],
    ]);
    schedulePlots();
}

async function run(showResult = false) {
    const button = form.querySelector('[type="submit"]');
    if (button.disabled) return;
    const inputs = Object.fromEntries([...new FormData(form)]
        .filter(([, value]) => value !== "")
        .map(([name, value]) => [name, form.elements[name] instanceof HTMLSelectElement ? value : Number(value)]));
    const input = form.elements.angular_velocity_type.selectedOptions[0].textContent;
    const mode = form.elements.modulation_type.selectedOptions[0].textContent;
    button.disabled = get("export").disabled = true;
    status.textContent = "正在计算解调结果…";
    try {
        const response = await fetch("/api/run", {
            method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(inputs),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error);
        result = data;
        overview = buildOverview(data);
        const optical = data.input;
        get("powerCalibration").textContent =
            `${format(optical.fiber_length_m / 1000)} km · ${format(optical.fiber_loss_db_per_km)} dB/km · 接收上限 ${format(optical.received_peak_power_w * 1000)} mW`;
        get("results").hidden = false;
        get("export").disabled = false;
        cursor.max = String(data.windows.length - 1);
        status.textContent = `${input}输入 · ${mode}调制 · ${data.input.sample_count} 个采样`;
        seek(0);
        if (showResult && narrow.matches) {
            get("parameters").open = false;
            get("resultTitle").scrollIntoView({block: "start"});
        }
    } catch (error) {
        status.textContent = "运行失败。请检查参数。 " + error.message;
        get("results").hidden = true;
        result = undefined;
    } finally {
        button.disabled = false;
    }
}

function updateFrequency() {
    const sine = form.elements.angular_velocity_type.value === "sine";
    get("sineFrequency").hidden = !sine;
    form.elements.sine_frequency_hz.disabled = !sine;
}

form.addEventListener("submit", event => {
    event.preventDefault();
    run(true);
});
form.elements.angular_velocity_type.addEventListener("change", updateFrequency);
get("rangeExample").onclick = () => {
    form.elements.angular_velocity_type.value = "constant";
    form.elements.angular_velocity_rad_s.value = "0.8";
    form.elements.modulation_type.value = "square";
    form.elements.noise_level.value = "0";
    updateFrequency();
};
get("editParameters").addEventListener("click", () => { get("parameters").open = true; });
narrow.addEventListener("change", () => { get("parameters").open = !narrow.matches; });
get("parameters").open = !narrow.matches;
updateFrequency();
cursor.oninput = () => seek(Number(cursor.value));
get("previous").onclick = () => seek(Number(cursor.value) - 1);
get("next").onclick = () => seek(Number(cursor.value) + 1);
get("export").onclick = () => {
    if (!result) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(result)], {type: "application/json"}));
    const link = document.createElement("a");
    link.href = url;
    link.download = `rog-${result.run_id}.json`;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
};
const selectors = document.querySelectorAll("[data-show-plot]");
for (const button of selectors) {
    button.onclick = () => {
        plots.dataset.active = button.dataset.showPlot;
        for (const item of selectors) item.setAttribute("aria-pressed", String(item === button));
        schedulePlots();
    };
}
for (const id of ["omega", "phase"]) {
    get(id).addEventListener("click", event => {
        if (!result) return;
        const width = event.currentTarget.clientWidth - margin.left - margin.right;
        const fraction = Math.max(0, Math.min(1, (event.offsetX - margin.left) / width));
        const [first, last] = overview.interval;
        const time = first + fraction * (last - first);
        const index = result.windows.reduce((best, item, i) =>
            Math.abs(item.time_s - time) < Math.abs(result.windows[best].time_s - time) ? i : best, 0);
        seek(index);
    });
}
new ResizeObserver(schedulePlots).observe(plots);
run();
