// Renders web/icons/icon.svg to the PNG icons the web app and home-screen shortcuts use.
//   node tests/render_icons.js
const { launch, sleep } = require("./browser.js"), fs = require("fs"), path = require("path");
const dir = path.join(__dirname, "..", "web", "icons");
(async () => {
  const b = await launch({ width: 512, height: 512 });
  await b.open("file://" + path.join(dir, "icon.svg"));
  for (const [name, size] of [["icon-512.png", 512], ["icon-192.png", 192], ["apple-touch-icon.png", 180]]) {
    await b.send("Emulation.setDeviceMetricsOverride", { width: 512, height: 512, deviceScaleFactor: size / 512, mobile: false });
    await sleep(200);
    const r = await b.send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: 512, height: 512, scale: 1 } });
    fs.writeFileSync(path.join(dir, name), Buffer.from(r.result.data, "base64"));
    console.log("wrote", name);
  }
  b.close(); process.exit(0);
})();
