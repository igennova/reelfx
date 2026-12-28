// Display text comes from JSON and is only assigned through textContent.
const chart = fx.data;
// Build the two rows on the foreground layer. All geometry scales with the frame.
const {W, H, dur} = fx;
const wide = W > H;
const width = Math.round(wide ? W * .38 : W * .77);
const u = width / 800;
const height = 294 * u;
const px = n => (n * u) + "px";
const left = wide ? (chart.side === "right" ? W * .94 - width : W * .06) : W * .095;
const y = chart.placement === "lower" ? H * .62 - height : H * (wide ? .09 : .14);
function box(parent, style, text) {
    const node = document.createElement("div");
    node.style.cssText = style;
    if (text !== undefined) node.textContent = text;
    parent.appendChild(node);
    return node;
}
const panel = box(fx.front, `position:absolute;left:${left}px;top:${y}px;width:${width}px;
    height:${height}px;padding:${px(30)} ${px(36)};border-radius:${px(26)};
    background:linear-gradient(110deg,#111b24,#182732);
    border:1px solid #ffffff40;box-shadow:0 ${px(14)} ${px(40)} #0005;color:#f9fbfc;`);
const peak = Math.max(...chart.values);
const enter = Math.min(.32, dur * .16);
const exit = Math.min(.26, dur * .14);
tl.fromTo(panel, {opacity:0, y:22*u}, {opacity:1, y:0, duration:enter, ease:"power3.out"}, 0);
chart.values.forEach((value, i) => {
    const row = box(panel, `margin-top:${px(i ? 32 : 0)};`);
    const header = box(row, `display:flex;align-items:baseline;justify-content:space-between;
        gap:${px(20)};white-space:nowrap;height:${px(72)};`);
    const label = box(header, `font:600 ${px(38)}/1.2 Montserrat,sans-serif;color:#c6d1dc;`, chart.labels[i]);
    const amount = box(header, `font:750 ${px(51)}/1.2 Montserrat,sans-serif;font-variant-numeric:tabular-nums;`,
                       String(value) + (chart.unit && chart.unit !== "%" ? " " : "") + chart.unit);
    const track = box(row, `height:${px(21)};background:#ffffff17;overflow:hidden;border-radius:${px(5)};`);
    const bar = box(track, `height:100%;width:${value / peak * 100}%;background:${i ? chart.accent : "#a0b4cc"};transform-origin:left center;`);
    const t = enter * .38 + i * Math.min(.25, dur * .14);
    tl.fromTo([label, amount], {opacity:0, y:8*u}, {opacity:1, y:0, duration:enter, ease:"power2.out"}, t);
    tl.fromTo(bar, {scaleX:0}, {scaleX:1, duration:Math.min(.6,dur*.32), ease:"power3.out"}, t);
});
tl.to(panel, {opacity:0, y:-12*u, duration:exit, ease:"power2.in"}, dur-exit);
