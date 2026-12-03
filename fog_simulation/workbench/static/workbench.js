const get = id => document.getElementById(id);
const form = get("configuration");
const cursor = get("cursor");
const status = get("status");
const colours = {truth: "#85c9fa", estimate: "#a7e3a7", window: "#f1cb88"};
const format = value => Number(value).toPrecision(5);
let result = null;

function draw(id, series, window) {
    const canvas = get(id);
    const width = canvas.clientWidth, height = canvas.clientHeight;
    if (!width || !height) return;
    const pixelRatio = globalThis.devicePixelRatio || 1;
    canvas.width = Math.round(width * pixelRatio);
    canvas.height = Math.round(height * pixelRatio);
    const ctx = canvas.getContext("2d");
    ctx.scale(pixelRatio, pixelRatio);
    const left = 64, top = 12, right = width - 12, bottom = height - 25;
    let min = Infinity, max = -Infinity;
    for (const {values} of series) {
        for (const value of values) {
            min = Math.min(min, value);
            max = Math.max(max, value);
        }
    }
    const pad = (max - min) * 0.08 || Math.max(Math.abs(max) * 0.1, 1e-8);
    min -= pad;
    max += pad;
    const firstTime = Math.min(...series.map(({time}) => time[0]));
    const lastTime = Math.max(...series.map(({time}) => time.at(-1)));
    const x = time => left + (right - left) * (time - firstTime) / (lastTime - firstTime || 1);
    const y = value => bottom - (bottom - top) * (value - min) / (max - min);
    ctx.fillStyle = "#f1cb8822";
    ctx.fillRect(x(window.start_s), top, Math.min(right, x(window.end_s)) - x(window.start_s), bottom - top);
    ctx.font = "11px system-ui";
    ctx.fillStyle = "#c5d6e0";
    ctx.strokeStyle = "#3b5266";
    for (let row = 0; row < 4; row++) {
        const line = top + (bottom - top) * row / 3;
        ctx.beginPath();
        ctx.moveTo(left, line);
        ctx.lineTo(right, line);
        ctx.stroke();
        ctx.fillText(format(max - (max - min) * row / 3), 4, line + 4);
    }
    ctx.fillText(firstTime.toFixed(4) + " s", left, height - 7);
    ctx.textAlign = "right";
    ctx.fillText(lastTime.toFixed(4) + " s", right, height - 7);
    for (const {time, values, colour} of series) {
        ctx.strokeStyle = colour;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        const stride = Math.max(1, Math.floor(values.length / (width * 2)));
        ctx.moveTo(x(time[0]), y(values[0]));
        for (let i = stride; i < values.length; i += stride) ctx.lineTo(x(time[i]), y(values[i]));
        ctx.lineTo(x(time.at(-1)), y(values.at(-1)));
        ctx.stroke();
        if (values.length === 1) {
            ctx.fillStyle = colour;
            ctx.fillRect(x(time[0]) - 2, y(values[0]) - 2, 4, 4);
        }
    }
    ctx.strokeStyle = colours.window;
    ctx.beginPath();
    ctx.moveTo(x(window.time_s), top);
    ctx.lineTo(x(window.time_s), bottom);
    ctx.stroke();
    canvas.dataset.firstTime = String(firstTime);
    canvas.dataset.lastTime = String(lastTime);
}

function seek(index) {
    if (!result) return;
    index = Math.max(0, Math.min(result.windows.length - 1, index));
    const window = result.windows[index];
    cursor.value = String(index);
    cursor.setAttribute("aria-valuetext", `第 ${index + 1} 窗，${format(window.time_s)} 秒`);
    get("previous").disabled = index === 0;
    get("next").disabled = index === result.windows.length - 1;
    const quality = {
        valid: "参考相位位于解调主值范围内",
        outside_principal_range: "仿真参考超出相位主值范围，估计有歧义",
    };
    get("quality").textContent = quality[window.quality] + (window.crosses_step ? " · 本窗跨越输入阶跃" : "");
    const rows = [
        ["采样区间", `${format(window.start_s)} 至 ${format(window.end_s)} s`],
        ["窗中心 / 可出值时间", `${format(window.time_s)} / ${format(window.available_s)} s`],
        ["角速度参考 / 估计", `${format(window.reference_angular_velocity_rad_s)} / ${format(window.estimated_angular_velocity_rad_s)} rad/s`],
        ["相位参考 / 估计", `${format(window.reference_phase_rad)} / ${format(window.estimated_phase_rad)} rad`],
        ["参考主值范围", `±${format(result.input.phase_limit_rad)} rad`],
    ];
    const list = get("readouts");
    list.replaceChildren();
    for (const [label, value] of rows) {
        const dt = document.createElement("dt"), dd = document.createElement("dd");
        dt.textContent = label;
        dd.textContent = value;
        list.append(dt, dd);
    }
    const signals = result.signals;
    const estimates = result.windows.map(item => item.estimated_phase_rad);
    draw("omega", [
        {time: signals.time_s, values: signals.angular_velocity_rad_s, colour: colours.truth},
        {time: signals.demodulation_time_s, values: signals.estimated_angular_velocity_rad_s, colour: colours.estimate},
    ], window);
    draw("phase", [
        {time: signals.time_s, values: signals.angular_velocity_rad_s.map(value => value * result.input.scale_factor_rad_per_rad_s), colour: colours.truth},
        {time: signals.demodulation_time_s, values: estimates, colour: colours.estimate},
    ], window);
    const from = Math.round(window.start_s * result.input.sampling_rate_hz);
    const to = Math.round(window.end_s * result.input.sampling_rate_hz);
    draw("power", [{time: signals.time_s.slice(from, to), values: signals.noisy_power_w.slice(from, to), colour: colours.truth}], window);
}

form.addEventListener("submit", async event => {
    event.preventDefault();
    const inputs = Object.fromEntries([...new FormData(form)].map(([name, value]) =>
        [name, form.elements[name] instanceof HTMLSelectElement ? value : Number(value)]));
    const button = form.querySelector('[type="submit"]');
    button.disabled = true;
    status.textContent = "正在计算…";
    try {
        const response = await fetch("/api/run", {
            method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(inputs),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error);
        result = data;
        get("results").hidden = false;
        cursor.max = String(data.windows.length - 1);
        status.textContent = `${data.input.sample_count} 个光学采样 · ${data.windows.length} 个完整解调窗`;
        seek(0);
    } catch (error) {
        status.textContent = "运行失败。 " + error.message;
    } finally {
        button.disabled = false;
    }
});
get("rangeExample").onclick = () => {
    form.elements.angular_velocity_type.value = "constant";
    form.elements.angular_velocity_rad_s.value = "0.8";
    form.elements.modulation_type.value = "square";
    form.elements.noise_level.value = "0";
};
cursor.oninput = () => seek(Number(cursor.value));
get("previous").onclick = () => seek(Number(cursor.value) - 1);
get("next").onclick = () => seek(Number(cursor.value) + 1);
get("export").onclick = () => {
    const url = URL.createObjectURL(new Blob([JSON.stringify(result)], {type: "application/json"}));
    const link = document.createElement("a");
    link.href = url;
    link.download = `rog-${result.run_id}.json`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
};
for (const id of ["omega", "phase"]) {
    get(id).addEventListener("click", event => {
        const canvas = event.currentTarget;
        const width = canvas.clientWidth;
        const fraction = Math.max(0, Math.min(1, (event.offsetX - 64) / (width - 76)));
        const target = Number(canvas.dataset.firstTime) + fraction * (canvas.dataset.lastTime - canvas.dataset.firstTime);
        const index = result.windows.reduce((best, item, i) =>
            Math.abs(item.time_s - target) < Math.abs(result.windows[best].time_s - target) ? i : best, 0);
        seek(index);
    });
}
new ResizeObserver(() => seek(Number(cursor.value))).observe(get("results"));
