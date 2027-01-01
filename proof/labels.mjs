import http from 'node:http'
import { chromium } from 'playwright-core'
http.createServer((q, r) => { r.setHeader('content-type', 'text/html'); r.end('<p>x') }).listen(8123)
for (const lang of ['en-US', 'de', 'zh-CN']) {
  const c = await chromium.launchPersistentContext(`${process.env.RUNNER_TEMP}/prof-${lang}`, { channel: 'chrome', headless: true, args: [`--lang=${lang}`, '--use-fake-ui-for-media-stream'], ignoreDefaultArgs: ['--mute-audio'] })
  const p = c.pages()[0]
  await p.goto('http://localhost:8123')
  console.log('LABELS', lang, JSON.stringify(await p.evaluate(async () => {
    try { (await navigator.mediaDevices.getUserMedia({ audio: true })).getTracks().forEach(t => t.stop()) } catch (e) { return String(e) }
    return (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === 'audioinput').map(d => [d.deviceId.slice(0, 14), d.label])
  })))
  await c.close()
}
process.exit(0)
