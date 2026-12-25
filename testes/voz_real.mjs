// Testa a voz no aplicativo compilado: gravação no lugar do microfone, reconhecimento de fala e Claude de verdade.
// Uso: node voz_real.mjs PASTA_DE_TESTE EXE GRAVACAO.wav   (não toca nos dados do app instalado)
import { spawn, execFileSync } from 'node:child_process'
import { readFileSync, writeFileSync, rmSync } from 'node:fs'
const [pasta, exe, wav] = process.argv.slice(2), dorme = n => new Promise(r => setTimeout(r, n)), U = 'http://127.0.0.1:8796/'
rmSync(pasta + '/dados', { recursive: true, force: true })
const env = { ...process.env, VULTO_ED_DADOS: pasta + '/dados', VULTO_ED_PORTA: '8796', WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS: `--remote-debugging-port=9333 --use-fake-device-for-media-stream --use-file-for-fake-audio-capture=${wav}%noloop` }
const ate = async (f, n = 30000) => { for (const fim = Date.now() + n; Date.now() < fim; await dorme(250)) { try { const v = await f(); if (v) return v } catch {} } throw Error('demorou: ' + f) }
const api = async (r, c) => (await fetch(U + 'api/' + r, { method: c ? 'POST' : 'GET', body: c && JSON.stringify(c), headers: { 'Content-Type': 'application/json', 'X-Vulto': readFileSync(pasta + '/dados/painel.key', 'utf8').trim() } })).json()
const p = spawn(exe, ['--escondido'], { env })
try {
  await ate(() => api('fila'))
  for (const nome of ['Greg Exemplo', 'Dana Exemplo', 'Joey Exemplo']) await api('salvar-cliente', { nome })
  await dorme(3000)
  const janela = () => execFileSync('powershell', ['-NoProfile', '-Command', `(Get-Process -Id ${p.pid}).MainWindowHandle`]).toString().trim()
  console.log('escondido, sem janela:', janela() === '0')
  spawn(exe, [], { env }) // a pessoa clica no atalho
  const alvo = await ate(async () => (await (await fetch('http://127.0.0.1:9333/json')).json()).find(x => x.url.startsWith(U)))
  console.log('atalho abre a janela:', janela() !== '0')
  const ws = new WebSocket(alvo.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r)
  let n = 0; const esperando = {}
  ws.onmessage = e => { const d = JSON.parse(e.data); esperando[d.id]?.(d.result) }
  const cdp = (method, params = {}) => new Promise(r => { esperando[++n] = r; ws.send(JSON.stringify({ id: n, method, params })) })
  const js = async t => (await cdp('Runtime.evaluate', { expression: t, awaitPromise: true, userGesture: true, returnByValue: true })).result.value
  const foto = async nome => writeFileSync(`${pasta}/${nome}.png`, Buffer.from((await cdp('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
  await ate(() => js("document.readyState === 'complete' && !!document.querySelector('.cliente')"))
  await js("location.hash = 'voz'"); await ate(() => js("!!document.querySelector('.gravador .forte')"))
  await js("document.querySelector('.gravador .forte').click()")
  await ate(() => js("!!document.querySelector('.faixa')")); const t0 = Date.now()
  await dorme(6500); await foto('gravando'); await dorme(3000)
  await js("document.querySelector('.gravador .forte').click()"); const t1 = Date.now(); await dorme(600); await foto('escrevendo')
  await ate(() => js("!!document.querySelector('.ouvido')"), 60000); console.log('escreveu em', (Date.now() - t1) / 1000, 's:', await js("document.querySelector('.ouvido p').innerText"))
  await ate(() => js("!!document.querySelector('.falados')"), 60000); console.log('entendeu em', (Date.now() - t1) / 1000, 's:', await js("[...document.querySelectorAll('.falados li')].map(l => [...l.querySelectorAll('input')].map(i => i.value).join(' ')).join(' | ')"))
  await foto('conferir')
  await js("document.querySelector('.form').requestSubmit()"); await dorme(1500); await foto('salvo')
  console.log('salvo:', JSON.stringify((await api('lembretes')).lembretes))
} catch (e) { console.log('FALHOU', e.message) } finally {
  execFileSync(exe, ['--sair'], { env }); await dorme(500); console.log('fechou:', p.exitCode !== null || !(await fetch(U).catch(() => null))); process.exit()
}
