// Drives headless Chrome over the DevTools protocol (no packages needed: node 22+ has WebSocket).
//   const b = await launch(); await b.open(url); await b.eval("expr"); b.close();
const { spawn } = require("child_process");
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function launch({ width = 412, height = 900, port = 9333 + Math.floor(Math.random() * 500) } = {}) {
  const dir = require("fs").mkdtempSync(require("os").tmpdir() + "/sarumschola-chrome-");
  const proc = spawn(CHROME, ["--headless=new", "--disable-gpu", `--remote-debugging-port=${port}`, `--user-data-dir=${dir}`,
    "--autoplay-policy=no-user-gesture-required", "--mute-audio", "--allow-file-access-from-files", `--window-size=${width},${height}`, "about:blank"], { stdio: "ignore" });
  let target;
  for (let i = 0; i < 200 && !target; i++) {
    await sleep(150);
    try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === "page"); } catch (e) {}
  }
  if (!target) throw new Error("chrome did not start");
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise(r => ws.onopen = r);
  let id = 0; const pending = {}, errors = [];
  ws.onmessage = m => {
    const d = JSON.parse(m.data);
    if (d.id && pending[d.id]) { pending[d.id](d); delete pending[d.id]; }
    if (d.method === "Runtime.exceptionThrown") errors.push(d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text);
  };
  const send = (method, params = {}) => new Promise(r => { pending[++id] = r; ws.send(JSON.stringify({ id, method, params })); });
  await send("Runtime.enable"); await send("Page.enable");
  await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 2, mobile: true });
  return {
    errors, send, sleep,
    async open(url) { await send("Page.navigate", { url }); await sleep(900); },
    async eval(expr) {
      const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
      if (r.result.exceptionDetails) throw new Error(r.result.exceptionDetails.exception?.description || "eval failed");
      return r.result.result.value;
    },
    async shot(file, full) {
      const r = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: !!full });
      require("fs").writeFileSync(file, Buffer.from(r.result.data, "base64"));
    },
    close() { ws.close(); proc.kill(); },
  };
}
module.exports = { launch, sleep };
