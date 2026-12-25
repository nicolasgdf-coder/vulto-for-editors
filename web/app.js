'use strict'
const $ = s => document.querySelector(s)
// Monta elementos sempre como texto: nada vindo de fora vira código na página.
function h(tag, props, ...filhos) {
  const e = document.createElement(tag)
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v)
    else if (k === 'flex') e.style.flex = v
    else if (k in e && k !== 'list') e[k] = v
    else e.setAttribute(k, v)
  }
  e.append(...filhos.flat(3).filter(x => x != null && x !== false && x !== ''))
  return e
}
const NS = 'http://www.w3.org/2000/svg'
const svg = (tag, at, ...f) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); e.append(...f); return e }
const icone = d => svg('svg', { viewBox: '0 0 24 24', class: 'i', 'aria-hidden': 'true' }, svg('path', { d }))
const I = { corte: 'M6 9a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM6 21a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM20 4L8.100 15.900M14.500 14.500L20 20M8.100 8.100L12 12', radar: 'M12 12l6-6M21 12a9 9 0 1 1-4-7.500M16 12a4 4 0 1 1-2-3.500', ajuste: 'M4 7h9M17 7h3M4 17h3M11 17h9M15 5v4M9 15v4', mais: 'M12 5v14M5 12h14',
  pasta: 'M3 6h6l2 2h10v11H3z', certo: 'M5 12.500l4.500 4.500L19 7.500', nuvem: 'M7 18a4 4 0 0 1-.500-7.970A6 6 0 0 1 18 9.500 4.300 4.300 0 0 1 17.500 18zM12 15.500V11M10 12.800l2-2 2 2', cima: 'M6 14l6-6 6 6', baixo: 'M6 10l6 6 6-6', x: 'M6 6l12 12M18 6L6 18', lapis: 'M4 20l1-4L16 5l3 3L8 19z', lixo: 'M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13', agenda: 'M4 6h16v14H4zM4 10.500h16M8.500 3.500v5M15.500 3.500v5', antes: 'M14 6l-6 6 6 6', depois: 'M10 6l6 6-6 6', voz: 'M12 3.500a3 3 0 0 0-3 3V11a3 3 0 0 0 6 0V6.500a3 3 0 0 0-3-3zM5.500 11a6.500 6.500 0 0 0 13 0M12 17.500V21', celular: 'M8 3h8a1.500 1.500 0 0 1 1.500 1.500v15A1.500 1.500 0 0 1 16 21H8a1.500 1.500 0 0 1-1.500-1.500v-15A1.500 1.500 0 0 1 8 3zM11 18h2', toca: 'M8 5v14l11-7z', fila: 'M4 6h16M4 12h10M4 18h7M17 13v7l5-3.500z', gente: 'M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM2 21a7 7 0 0 1 14 0M16 3.500a4 4 0 0 1 0 7M18 14.500a7 7 0 0 1 4 6.500', filme: 'M4 4h16v16H4zM8 4v16M16 4v16M4 9h4M4 15h4M16 9h4M16 15h4', alerta: 'M12 3l10 18H2zM12 10v5M12 18v.500', pausa: 'M8 5v14M16 5v14' }
const SENHA = $('meta[name=vulto]').content
let E = null, F = null, vez = 0

async function api(rota, corpo) {
  let r
  try { r = await fetch('/api/' + rota, corpo ? { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Vulto': SENHA }, body: JSON.stringify(corpo) } : { headers: { 'X-Vulto': SENHA } }) } catch { throw Error('O Vulto for Editors está desligado. Abra de novo pelo atalho.') }
  const d = await r.json()
  if (!r.ok) throw Error(d.erro)
  return d
}
let relogio
function recado(t) { const r = $('#recado'), aberto = () => r.matches(':popover-open'); r.textContent = t; if (r.showPopover) { if (aberto()) r.hidePopover(); r.showPopover() } clearTimeout(relogio); relogio = setTimeout(() => { r.textContent = ''; if (r.showPopover && aberto()) r.hidePopover() }, 5500) } // por cima de tudo, até de uma janela aberta
async function comBotao(b, texto, f) {
  const antes = [...b.childNodes]; b.disabled = true; b.textContent = texto
  try { return await f() } catch (e) { recado(e.message) } finally { b.disabled = false; if (b.textContent === texto) b.replaceChildren(...antes) }
}
const botao = (rotulo, f, { classe = '', ic, espera = 'Um instante…', ...mais } = {}) => { const b = h('button', { type: 'button', className: classe, ...mais, onclick: () => comBotao(b, espera, f) }, ic && icone(ic), rotulo); return b }
const soIcone = (rotulo, ic, f, mais = {}) => { const b = h('button', { type: 'button', className: 'leve pequeno', title: rotulo, 'aria-label': rotulo, ...mais, onclick: e => { e.preventDefault(); e.stopPropagation(); f().catch(x => recado(x.message)) } }, icone(ic)); return b }
const opcoes = (l, v) => l.map(([k, t]) => h('option', { value: k, selected: String(k) === String(v) }, t))
const numero = n => n == null ? '?' : new Intl.NumberFormat('pt-BR', n >= 10000 ? { notation: 'compact', maximumFractionDigits: 1 } : {}).format(n)
const tempo = s => s == null ? '' : Math.floor(s / 60) + ':' + String(Math.round(s) % 60).padStart(2, '0')
const quando = s => { const d = (Date.now() / 1000 - s) / 86400, f = new Intl.RelativeTimeFormat('pt-BR', { numeric: 'auto' }); return d < 1 / 24 ? f.format(-Math.max(1, Math.floor(d * 1440)), 'minute') : d < 1 ? f.format(-Math.floor(d * 24), 'hour') : d < 30 ? f.format(-Math.floor(d), 'day') : new Date(s * 1000).toLocaleDateString('pt-BR') }
const plural = (n, um, varios) => `${n} ${n === 1 ? um : varios}`
const copiar = async (t, m) => { await navigator.clipboard.writeText(t); recado(m) }
function janela(larga, ...partes) { const j = $('#janela'); j.className = larga ? 'larga' : ''; j.replaceChildren(...partes.flat().filter(Boolean)); if (!j.open) j.showModal(); return j }
const fechar = () => $('#janela').close()
$('#janela').addEventListener('close', () => $('#janela').replaceChildren()) // para o vídeo que estava tocando
function confirmar(pergunta, detalhe, sim, f) {
  janela(false, h('h2', { id: 'janela-titulo' }, pergunta), h('p', { className: 'fraco' }, detalhe), h('div', { className: 'botoes' }, botao(sim, async () => { await f(); fechar() }, { classe: 'perigo' }), h('button', { onclick: fechar }, 'Cancelar')))
}

/* ---------- Edição: clientes ---------- */
const FUSOS = [['', 'Não sei'], ['America/New_York', 'Nova York, Flórida (leste dos EUA)'], ['America/Chicago', 'Texas, Chicago (centro dos EUA)'], ['America/Denver', 'Denver, Utah (montanha)'], ['America/Los_Angeles', 'Califórnia (oeste dos EUA)'], ['America/Toronto', 'Toronto'], ['America/Vancouver', 'Vancouver'], ['Europe/London', 'Londres'], ['Europe/Dublin', 'Dublin'], ['Europe/Lisbon', 'Lisboa'], ['Europe/Berlin', 'Berlim'], ['Asia/Dubai', 'Dubai'], ['Australia/Sydney', 'Sydney']]
const horaDele = f => { try { return f ? new Date().toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit', timeZone: f }) + ' lá agora' : '' } catch { return '' } }
const letra = n => h('span', { className: 'letra', 'aria-hidden': 'true' }, (n || '?')[0].toUpperCase())
const subabas = atual => { const n = F ? F.itens.filter(x => x.status !== 'pronto').length : 0
  return h('div', { className: 'abas' }, [['edicao', 'Clientes', 0, I.gente], ['fila', 'Fila', n, I.fila], ['prontos', 'Prontos', 0, I.filme]].map(([k, t, c, ic]) => h('a', { href: '#' + k, 'aria-current': k === atual ? 'page' : null }, icone(ic), t, c ? h('i', {}, c) : null))) }

const vazio = (ic, titulo, texto, ...f) => h('div', { className: 'painel vazio' }, h('span', { className: 'simbolo' }, icone(ic)), h('h2', {}, titulo), h('p', {}, texto), f)
const capaPagina = (ic, titulo, texto, ...f) => h('div', { className: 'capa' }, h('span', { className: 'simbolo' }, icone(ic)), h('div', {}, h('h1', {}, titulo), h('p', { className: 'fraco' }, texto)), h('div', { className: 'botoes' }, f))
function resumoDoDia() {
  const n = s => F.itens.filter(t => t.status === s).length, agora = F.itens.find(t => t.status === 'editando'), erros = n('erro')
  const c = (href, ic, valor, nome, classe) => h('a', { href, className: 'numero-dia ' + (classe || '') }, h('span', { className: 'simbolo' }, icone(ic)), h('div', {}, h('b', {}, valor), h('span', {}, nome)))
  return h('div', { className: 'dia-a-dia' },
    agora ? h('a', { href: '#fila', className: 'numero-dia editando' }, anel(t100(agora)), h('div', {}, h('b', {}, agora.nome), h('span', {}, agora.detalhe || 'Editando agora'))) : c('#fila', I.corte, F.ligada ? 'Livre' : 'Pausada', 'edição agora'),
    c('#fila', I.fila, n('na_fila'), 'na fila'), erros ? c('#fila', I.alerta, erros, erros === 1 ? 'precisa de você' : 'precisam de você', 'atencao') : null, c('#prontos', I.certo, n('pronto'), n('pronto') === 1 ? 'vídeo pronto' : 'vídeos prontos'))
}

function clientes() {
  const novo = h('button', { className: 'cliente novo', onclick: () => editarCliente({}) }, icone(I.mais), 'Novo cliente')
  if (!E.clientes.length) return [vazio(I.gente, 'Cadastre seu primeiro cliente', 'Cada cliente guarda os moldes, a pasta dos vídeos e os pedidos dele.', h('button', { className: 'forte', onclick: () => editarCliente({}) }, icone(I.mais), 'Novo cliente'))]
  return [resumoDoDia(), h('div', { className: 'topo' }, h('h2', {}, 'Seus clientes'), h('span', { className: 'fraco' }, 'Escolha um para mandar vídeos')), h('div', { className: 'clientes' }, E.clientes.map(c => h('a', { className: 'cliente', href: '#cliente/' + c.id },
    h('div', { className: 'quem' }, letra(c.nome), h('div', {}, h('h3', {}, c.nome), h('span', { className: 'meta' }, [c.arroba && '@' + c.arroba, horaDele(c.fuso)].filter(Boolean).join(' · ') || 'Sem Instagram'))),
    h('div', { className: 'conta' }, h('span', {}, h('b', {}, c.moldes), c.moldes === 1 ? 'molde' : 'moldes'), h('span', {}, h('b', {}, c.na_fila), 'na fila'), h('span', {}, h('b', {}, c.prontos), c.prontos === 1 ? 'pronto' : 'prontos')))), novo)]
}
function editarCliente(c) {
  const f = h('form', { className: 'form', onsubmit: async e => {
    e.preventDefault(); const d = Object.fromEntries(new FormData(f)); if (c.id) d.id = c.id
    try { const r = await api('salvar-cliente', d); fechar(); E = null; if (location.hash === '#cliente/' + r.id) mostrar(); else location.hash = 'cliente/' + r.id } catch (x) { recado(x.message) }
  } }, h('h2', { id: 'janela-titulo' }, c.id ? 'Editar cliente' : 'Novo cliente'),
    h('div', { className: 'linha' }, h('label', {}, 'Nome', h('input', { name: 'nome', value: c.nome || '', required: true, maxLength: 80, placeholder: 'Nome do cliente' })), h('label', {}, 'Instagram', h('input', { name: 'arroba', value: c.arroba || '', maxLength: 60, placeholder: '@exemplo' }))),
    h('div', { className: 'linha' }, h('label', {}, 'Onde ele mora', h('select', { name: 'fuso' }, opcoes(FUSOS, c.fuso || ''))), h('label', {}, 'Idioma dos vídeos', h('select', { name: 'idioma' }, opcoes([['en', 'Inglês'], ['es', 'Espanhol'], ['pt', 'Português']], c.idioma || 'en')))),
    h('label', {}, 'Pedidos que valem para todos os vídeos dele', h('textarea', { name: 'obs', maxLength: 2000, placeholder: 'Ex.: sem emoji, legenda sempre embaixo, nunca cortar a piada do final' }, c.obs || '')),
    h('div', { className: 'botoes' }, h('button', { className: 'forte' }, 'Salvar'), h('button', { type: 'button', onclick: fechar }, 'Cancelar'),
      c.id && h('button', { type: 'button', className: 'perigo', onclick: () => confirmar(`Apagar ${c.nome}?`, 'Os moldes e a fila dele saem do app. Os vídeos prontos continuam na sua pasta e no Drive.', 'Apagar', async () => { await api('apagar-cliente', { id: c.id }); E = null; location.hash = 'edicao' }) }, icone(I.lixo), 'Apagar')))
  janela(false, f); f.querySelector('input').focus()
}

/* ---------- Edição: a página do cliente ---------- */
const S = {} // o que está escolhido em cada cliente
async function escolher(tipo, inicio) { const r = await api('escolher', { tipo, inicio }); return r.caminho }
async function cliente(id) {
  const d = await api('cliente', { id }), c = d.cliente, s = S[id] ||= { molde: null, videos: new Set(), obs: '', antes: false }
  const prontos = d.moldes.filter(m => m.pronto)
  if (!prontos.some(m => m.id === s.molde)) s.molde = prontos.length === 1 ? prontos[0].id : null
  const existem = new Set(d.videos.map(v => v.chave)); s.videos = new Set([...s.videos].filter(k => existem.has(k)))
  if (d.moldes.some(m => !m.pronto && !m.erro)) setTimeout(() => location.hash === '#cliente/' + id && !$('#janela').open && mostrar(), 2500)

  const texto = h('div', {}), disparo = h('button', { className: 'forte', type: 'button', onclick: () => comBotao(disparo, 'Colocando na fila…', async () => {
    const r = await api('editar', { cliente: c.id, molde: s.molde, videos: [...s.videos], obs: s.obs, antes: s.antes }); s.videos.clear(); s.obs = ''
    recado(r.n === 1 ? 'Vídeo na fila.' : `${r.n} vídeos na fila. Eles são editados um depois do outro.`); location.hash = 'fila'
  }) }, icone(I.corte), 'Editar')
  const barra = h('div', { className: 'disparar' }, texto, disparo)
  const contar = () => {
    const m = d.moldes.find(x => x.id === s.molde), n = s.videos.size
    texto.replaceChildren(h('b', {}, n ? plural(n, 'vídeo escolhido', 'vídeos escolhidos') : 'Nenhum vídeo escolhido'), h('div', { className: 'meta' }, m ? `Molde: ${m.nome}` : 'Escolha um molde'))
    disparo.disabled = !(m && n); disparo.lastChild.textContent = n > 1 ? `Editar ${n} vídeos` : 'Editar'
  }
  const cartaMolde = m => {
    const v = m.pronto && h('video', { muted: true, loop: true, playsInline: true, preload: 'none', hidden: true, src: `/arquivo/molde/${m.id}/previa.mp4` })
    const e = h('label', { className: 'molde', onmouseenter: () => { if (v) { v.hidden = false; v.play().catch(() => {}) } }, onmouseleave: () => { if (v) { v.pause(); v.hidden = true } } },
      h('div', { className: 'tela' }, m.pronto ? h('img', { src: `/arquivo/molde/${m.id}/capa.jpg`, alt: '' }) : null, v, h('span', { className: 'certo' }, icone(I.certo)), h('span', { className: 'selo' }, m.erro ? 'Com erro' : m.pronto ? tempo(m.duracao) : 'Preparando…')),
      h('input', { type: 'radio', name: 'molde', checked: m.id === s.molde, disabled: !m.pronto, onchange: () => { s.molde = m.id; contar() } }),
      h('div', { className: 'pe' }, h('div', {}, h('h3', {}, m.nome), h('span', { className: 'meta' }, m.usos ? plural(m.usos, 'vídeo feito', 'vídeos feitos') : 'Ainda não usado')), soIcone('Editar molde', I.lapis, async () => editarMolde(m, c.id))))
    return e
  }
  const lista = d.videos.map(v => {
    const caixa = h('input', { type: 'checkbox', checked: s.videos.has(v.chave), onchange: () => { caixa.checked ? s.videos.add(v.chave) : s.videos.delete(v.chave); contar() } })
    return h('label', { className: 'cru' }, h('img', { src: `/arquivo/mini/${v.chave}.jpg`, alt: '', loading: 'lazy' }), h('div', {}, h('h3', { title: v.nome }, v.nome), h('span', { className: 'meta' }, { pronto: 'Já editado', na_fila: 'Na fila', editando: 'Editando agora', erro: 'Deu erro' }[v.situacao] || quando(v.em))), caixa)
  })
  const novos = d.videos.filter(v => !v.situacao)
  const mudarPasta = async () => { const p = await escolher('pasta', c.pasta); if (p) { await api('pasta', { id, pasta: p }); s.videos.clear(); mostrar() } }
  const passo = (n, titulo, lado, ...corpo) => h('section', { className: 'passo' }, h('i', { 'aria-hidden': 'true' }, n), h('div', {}, h('div', { className: 'topo' }, h('h2', {}, titulo), lado), corpo))
  contar()
  return [h('div', { className: 'topo' }, h('div', { className: 'quem' }, letra(c.nome), h('div', {}, h('h1', {}, c.nome), h('span', { className: 'meta' }, [c.arroba && '@' + c.arroba, horaDele(c.fuso)].filter(Boolean).join(' · ')))), h('div', { className: 'botoes' }, h('a', { className: 'botao leve', href: '#edicao' }, 'Todos os clientes'), h('button', { onclick: () => editarCliente(c) }, icone(I.lapis), 'Editar cliente'))),
    passo(1, 'Escolha o molde', null, h('div', { className: 'moldes' }, d.moldes.map(cartaMolde), h('button', { className: 'novo', onclick: () => editarMolde({}, c.id) }, icone(I.mais), 'Adicionar molde'))),
    passo(2, 'Escolha os vídeos', novos.length > 1 && h('button', { className: 'pequeno', onclick: () => { novos.forEach(v => s.videos.add(v.chave)); mostrar() } }, `Marcar os ${novos.length} novos`),
      c.pasta ? h('div', { className: 'pastinha' }, icone(I.pasta), h('span', {}, c.pasta), botao('Trocar pasta', mudarPasta, { classe: 'pequeno', espera: 'Escolha na janela…' }), h('button', { className: 'pequeno', onclick: mostrar }, 'Atualizar'))
        : h('div', { className: 'painel vazio' }, h('p', {}, 'Selecione a pasta do seu PC onde estão os vídeos crus deste cliente.'), botao('Selecionar pasta', mudarPasta, { classe: 'forte', ic: I.pasta, espera: 'Escolha na janela…' })),
      d.aviso && h('p', { className: 'ruim' }, d.aviso), c.pasta && !d.aviso && (lista.length ? h('div', { className: 'crus' }, lista) : h('p', { className: 'fraco' }, 'Não há vídeos nesta pasta.'))),
    passo(3, 'Algum recado para esta edição?', null, h('div', { className: 'form estreito' }, h('textarea', { 'aria-label': 'Recado para esta edição', maxLength: 2000, placeholder: 'Opcional. Ex.: destacar a palavra “free”, usar a logo dele no final', oninput: e => { s.obs = e.target.value } }, s.obs),
      h('label', { className: 'marcar' }, h('input', { type: 'checkbox', checked: s.antes, onchange: e => { s.antes = e.target.checked } }), h('span', {}, h('b', {}, 'Gerar também o “antes”'), 'O vídeo cru com os mesmos cortes, sincronizado, para o antes e depois do seu Instagram.')))),
    barra]
}
function editarMolde(m, cli) {
  let caminho = null
  const nome = h('input', { name: 'nome', value: m.nome || '', required: true, maxLength: 80, placeholder: 'Ex.: Minimalista com legenda central' }), qual = h('span', { className: 'meta' }, 'Pode ser um vídeo que ele gosta ou um que você já editou.')
  const f = h('form', { className: 'form', onsubmit: async e => {
    e.preventDefault(); if (!m.id && !caminho) return recado('Escolha o vídeo do molde.')
    const d = { ...Object.fromEntries(new FormData(f)), ...(m.id ? { id: m.id } : { cliente: cli, arquivo: caminho }) }
    await comBotao(f.querySelector('.forte'), 'Salvando…', async () => { await api('salvar-molde', d); fechar(); mostrar() })
  } }, h('h2', { id: 'janela-titulo' }, m.id ? 'Editar molde' : 'Novo molde'),
    !m.id && h('div', { className: 'pastinha' }, qual, botao('Escolher vídeo', async () => { const p = await escolher('video'); if (p) { caminho = p; const n = p.split(/[\\/]/).pop(); qual.textContent = n; if (!nome.value) nome.value = n.replace(/\.\w+$/, '').slice(0, 60) } }, { classe: 'pequeno', espera: 'Escolha na janela…' })),
    h('label', {}, 'Nome', nome),
    h('label', {}, 'O que você quer copiar dele', h('textarea', { name: 'notas', maxLength: 3000, placeholder: 'Opcional. Ex.: a legenda de uma palavra por vez e as telas brancas. Sem os emojis.' }, m.notas || '')),
    m.id && h('label', {}, 'O que este molde já aprendeu com seus ajustes', h('textarea', { name: 'regras', maxLength: 4000, placeholder: 'Quando você pedir um ajuste e marcar “lembrar”, ele aparece aqui.' }, m.regras || '')),
    h('div', { className: 'botoes' }, h('button', { className: 'forte' }, 'Salvar'), h('button', { type: 'button', onclick: fechar }, 'Cancelar'),
      m.aprendido && botao('Recomeçar do vídeo', async () => { await api('recomecar-molde', { id: m.id }); fechar(); recado('Na próxima edição, o molde será estudado do zero.') }, { title: 'Esquece o projeto da última edição e volta a olhar só o vídeo do molde' }),
      m.id && h('button', { type: 'button', className: 'perigo', onclick: () => confirmar(`Apagar o molde “${m.nome}”?`, 'Os vídeos já feitos com ele continuam guardados.', 'Apagar', async () => { await api('apagar-molde', { id: m.id }); mostrar() }) }, icone(I.lixo), 'Apagar')))
  janela(false, f)
}

/* ---------- Edição: fila ---------- */
const ETAPAS = [['preparar', 'Preparar', 1.2], ['referencia', 'Molde', 1.3], ['cortes', 'Cortes', 1.2], ['motions', 'Motions', 2.4], ['render', 'Render', 1.8], ['conferir', 'Conferir', 1.1], ['entregar', 'Entregar', .9]]
const t100 = t => { const n = Math.max(0, ETAPAS.findIndex(e => e[0] === t.etapa)), soma = l => l.reduce((s, e) => s + e[2], 0); return Math.round(100 * (soma(ETAPAS.slice(0, n)) + ETAPAS[n][2] * (t.pct || 0) / 100) / soma(ETAPAS)) }
const anel = p => h('span', { className: 'anel', style: `--p:${p}%`, role: 'img', 'aria-label': `${p}% das etapas` }, h('b', {}, p + '%'))
function regua(t) {
  const n = Math.max(0, ETAPAS.findIndex(e => e[0] === t.etapa))
  return h('div', { className: 'regua', role: 'img', 'aria-label': `Etapa ${n + 1} de 7: ${ETAPAS[n][1]}` }, ETAPAS.map(([, nome, peso], k) => h('div', { className: 'clipe' + (k < n ? ' feito' : k === n ? ' agora' : ''), flex: `${peso} 1 0` }, nome)))
}
const acao = (rota, corpo, m) => async () => { await api(rota, corpo); if (m) recado(m); await olhar(); mostrar() }
function fila() {
  const ls = F.itens.filter(t => t.status !== 'pronto'), agora = ls.filter(t => t.status === 'editando'), espera = ls.filter(t => t.status === 'na_fila'), erros = ls.filter(t => t.status === 'erro')
  const parada = F.volta || F.espera, frase = F.volta ? `O limite do Claude foi atingido. A fila continua sozinha às ${new Date(F.volta * 1000).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })}.` : F.espera ? F.espera.texto : F.ligada ? 'Um vídeo por vez. Quando termina um, começa o próximo.' : agora.length ? 'Fila pausada. O vídeo de agora termina, e os outros esperam.' : 'Clique em Continuar quando quiser que ela ande.'
  const partes = [capaPagina(I.fila, F.volta || F.espera ? 'A fila está esperando' : F.ligada ? 'Fila de edição' : 'Fila pausada', frase, parada && botao('Tentar agora', acao('ligar', { ligada: true }), { classe: 'forte' }),
    botao(F.ligada ? 'Pausar fila' : 'Continuar fila', acao('ligar', { ligada: !F.ligada }), { ic: F.ligada ? I.pausa : I.toca, classe: F.ligada ? '' : 'forte' }))]
  if (!ls.length) partes.push(vazio(I.filme, 'A fila está vazia', 'Abra um cliente, escolha o molde e os vídeos. Você pode mandar vários de uma vez.', h('a', { className: 'botao forte', href: '#edicao' }, 'Ver clientes')))
  const tirar = t => t.versao > 1 ? async () => confirmar('Cancelar este ajuste?', 'O vídeo volta para Prontos do jeito que estava.', 'Cancelar ajuste', acao('tirar', { id: t.id }, 'Ajuste cancelado.')) : t.status === 'erro' ? async () => confirmar('Tirar este vídeo da lista?', 'O vídeo original não é apagado.', 'Tirar', acao('tirar', { id: t.id })) : acao('tirar', { id: t.id }, 'Tirado da fila. O vídeo original não foi tocado.')
  const nome = t => h('div', {}, h('h3', {}, t.nome), h('span', { className: 'meta' }, [t.cliente, t.molde && 'molde ' + t.molde, t.duracao && tempo(t.duracao), t.ajuste && 'ajuste: ' + t.ajuste.slice(0, 80)].filter(Boolean).join(' · ')))
  for (const t of agora) partes.push(h('article', { className: 'item agora' }, h('div', { className: 'cab' }, anel(t100(t)), nome(t), botao('Parar', async () => confirmar('Parar esta edição?', 'O que já foi feito fica guardado. Você pode continuar depois em “Tentar de novo”.', 'Parar', acao('parar', { id: t.id }, 'Parando…')), { classe: 'pequeno' })), regua(t),
    h('div', { className: 'diz' }, h('span', {}, t.detalhe || 'Trabalhando…'), h('span', {}, `há ${Math.max(1, Math.round((F.agora - t.iniciado_em) / 60))} min`))))
  if (espera.length) partes.push(h('h2', { className: 'secao' }, 'Próximos'))
  espera.forEach((t, k) => partes.push(h('article', { className: 'item' }, h('div', { className: 'cab' }, h('span', { className: 'vez' }, k + 1), nome(t), h('div', { className: 'botoes' }, soIcone('Subir na fila', I.cima, acao('mover', { id: t.id, cima: true }), { disabled: !k }), soIcone('Descer na fila', I.baixo, acao('mover', { id: t.id }), { disabled: k === espera.length - 1 }), soIcone(t.versao > 1 ? 'Cancelar ajuste' : 'Tirar da fila', I.x, tirar(t)))))))
  if (erros.length) partes.push(h('h2', { className: 'secao' }, 'Precisam de você'))
  for (const t of erros) partes.push(h('article', { className: 'item falhou' }, h('div', { className: 'cab' }, nome(t), h('div', { className: 'botoes' }, botao('Tentar de novo', acao('tentar', { id: t.id }), { classe: 'pequeno' }), soIcone(t.versao > 1 ? 'Cancelar ajuste' : 'Tirar da fila', I.x, tirar(t)))), h('p', { className: 'ruim' }, t.erro)))
  return partes
}

/* ---------- Edição: prontos ---------- */
function nuvem(t) {
  if (t.drive === 'enviado') return h('div', { className: 'nuvem bom' }, icone(I.nuvem), t.publico ? 'No Drive, com link para o cliente' : 'No seu Google Drive')
  if (t.drive === 'enviando' || t.drive === 'esperando') return h('div', {}, h('div', { className: 'nuvem' }, icone(I.nuvem), t.drive === 'enviando' ? `Enviando para o Drive, ${t.drive_pct || 0}%` : 'Esperando para enviar ao Drive'), h('progress', { value: t.drive_pct || 0, max: 100, 'aria-label': 'Envio para o Drive' }))
  if (t.drive === 'erro') return h('div', { className: 'nuvem ruim' }, icone(I.nuvem), t.drive_erro || 'O envio falhou')
  return h('div', { className: 'nuvem' }, icone(I.nuvem), t.drive === 'antigo' ? 'O Drive ainda tem a versão anterior' : E.drive.conectado ? 'Só no computador' : 'Google Drive não conectado')
}
const linkCliente = async (t, msg) => { const r = await api('drive-link', { id: t.id }); await copiar(msg ? r.mensagem : r.link, msg ? 'Mensagem em inglês copiada, com o link.' : 'Link copiado. Quem tiver o link consegue ver o vídeo.'); await olhar() }
const botaoNuvem = t => t.drive === 'enviado' ? botao('Copiar link para o cliente', () => linkCliente(t), { classe: 'forte', title: 'Quem tiver o link poderá ver o vídeo' })
  : ['enviando', 'esperando'].includes(t.drive) ? null : E.drive.conectado ? botao('Enviar para o Drive', acao('drive-enviar', { id: t.id }), { classe: 'forte', ic: I.nuvem }) : h('a', { className: 'botao', href: '#ajustes' }, 'Conectar o Google Drive')
function prontos() {
  const ls = F.itens.filter(t => t.status === 'pronto')
  if (!ls.length) return [vazio(I.filme, 'Nenhum vídeo pronto ainda', 'Os vídeos editados aparecem aqui, já salvos na sua pasta de entregas.')]
  return [capaPagina(I.filme, plural(ls.length, 'vídeo pronto', 'vídeos prontos'), 'Assista antes de mandar para o cliente.', botao('Abrir pasta de entregas', () => api('abrir', { entregas: true }), { ic: I.pasta })),
    h('div', { className: 'prontos' }, ls.map(t => h('article', { className: 'pronto' }, h('button', { className: 'tela', 'aria-label': 'Assistir ' + t.nome, onclick: () => ver(t) }, h('img', { src: `/arquivo/capa/${t.id}.jpg?v=${t.versao}`, alt: '' }), svg('svg', { viewBox: '0 0 24 24' }, svg('path', { d: I.toca }))),
      h('div', { className: 'corpo' }, h('div', {}, h('h3', {}, t.nome), h('span', { className: 'meta' }, `${t.cliente} · ${quando(t.pronto_em)}`)), nuvem(t), botaoNuvem(t), h('button', { onclick: () => ver(t) }, 'Ver e ajustar')))))]
}
function ver(t) {
  const texto = h('textarea', { maxLength: 2000, placeholder: 'Ex.: legenda um pouco mais embaixo e zoom mais suave' }), lembrar = h('input', { type: 'checkbox', checked: true })
  const video = h('video', { controls: true, autoplay: true, src: `/arquivo/pronto/${t.id}.mp4?v=${t.versao}` }), troca = t.tem_antes && h('button', { className: 'pequeno', onclick: () => { const antes = video.src.includes('/pronto/'), s = video.currentTime; video.src = `/arquivo/${antes ? 'antes' : 'pronto'}/${t.id}.mp4?v=${t.versao}`; video.currentTime = s; video.play(); troca.textContent = antes ? 'Ver o depois' : 'Ver o antes' } }, 'Ver o antes')
  janela(true, h('div', { className: 'dupla' }, h('div', { className: 'form' }, t.existe ? video : h('p', { className: 'ruim' }, 'O arquivo não está mais na pasta de entregas.'), troca),
    h('div', { className: 'form' }, h('div', {}, h('h2', { id: 'janela-titulo' }, t.nome), h('span', { className: 'meta' }, `${t.cliente} · molde ${t.molde || 'apagado'}${t.versao > 1 ? ' · versão ' + t.versao : ''}`)),
      t.resumo && h('div', {}, h('p', {}, t.resumo.resumo), t.resumo.conferir.length ? [h('h3', {}, 'Confira antes de enviar'), h('ul', { className: 'fraco' }, t.resumo.conferir.map(x => h('li', {}, x)))] : null),
      nuvem(t), h('div', { className: 'botoes' }, botaoNuvem(t), t.drive === 'enviado' && botao('Copiar mensagem em inglês', () => linkCliente(t, true)), t.existe && botao('Mostrar na pasta', () => api('abrir', { id: t.id }), { ic: I.pasta })),
      h('label', {}, 'Quer mudar alguma coisa?', texto), h('label', { className: 'marcar' }, lembrar, h('span', {}, h('b', {}, 'Lembrar neste molde'), 'Os próximos vídeos já saem com esse ajuste.')),
      h('div', { className: 'botoes' }, botao('Pedir ajuste', async () => { await api('ajuste', { id: t.id, texto: texto.value, lembrar: lembrar.checked }); fechar(); recado('Ajuste no começo da fila.'); await olhar(); location.hash = 'fila' }), h('button', { onclick: fechar }, 'Fechar'),
        h('button', { className: 'leve', onclick: () => confirmar('Tirar este vídeo da lista?', 'O arquivo pronto continua na sua pasta e no Drive, mas não dará mais para pedir ajustes.', 'Tirar da lista', acao('tirar', { id: t.id })) }, 'Tirar da lista')))))
}

/* ---------- Prospecção ---------- */
const abasP = a => h('div', { className: 'abas' }, [['prospeccao', 'Nova prospecção'], ['leads', 'Leads']].map(([k, t]) => h('a', { href: '#' + k, 'aria-current': k === a ? 'page' : null }, t)))
const guardado = () => { try { return JSON.parse(localStorage.prospeccao) } catch { return {} } }
function aoVivo(r) {
  const d = Object.entries(r.descartes).sort((a, b) => b[1] - a[1]), rodando = r.status === 'rodando'
  return h('div', { className: 'painel radar' }, h('div', { className: 'mira' + (rodando ? '' : ' parada') }, h('b', {}, r.aprovados)),
    h('div', {}, h('h2', {}, rodando ? r.detalhe : { pronta: 'Prospecção terminada', parada: 'Prospecção parada', erro: 'A prospecção deu erro' }[r.status]), !rodando && h('p', { className: r.status === 'erro' ? 'ruim' : 'fraco' }, r.detalhe),
      h('div', { className: 'numeros' }, h('span', {}, h('b', {}, `${r.aprovados} de ${r.pedido.meta}`), 'leads bons'), h('span', {}, h('b', {}, r.reservas), 'na reserva'), h('span', {}, h('b', {}, `${r.abertos} de ${r.pedido.limite}`), 'perfis abertos')),
      d.length ? h('div', { className: 'etiquetas' }, d.map(([k, n]) => h('span', {}, `${n} fora: ${k}`))) : null,
      h('p', {}), h('div', { className: 'botoes' }, rodando ? botao('Parar prospecção', async () => { await api('parar-prospeccao', {}); recado('Parando depois desta página…') }) : r.aprovados + r.reservas ? h('a', { className: 'botao forte', href: '#leads' }, 'Ver os leads') : null)))
}
async function prospeccao() {
  const r = F.rodada, L = await api('leads'), g = { nichos: ['coaches', 'infoprodutores'], nicho_livre: '', min: 1000, max: 10000, meta: 10, semana: 1, limite: 30, pais: 'us', publico: 'homens', ...guardado() }
  const vivo = h('div', { id: 'rodada' }, r && (r.status === 'rodando' || Date.now() / 1000 - r.fim < 43200) ? aoVivo(r) : null)
  if (r?.status === 'rodando') return [vivo, h('p', { className: 'fraco' }, 'Pode deixar esta janela aberta e ir trabalhar em outra coisa. Só não minimize o app, para ele conseguir ver as páginas.')]
  const escolhas = (tipo, nome, l, v) => h('div', { className: 'opcoes' }, l.map(([k, t, extra]) => h('label', {}, h('input', { type: tipo, name: nome, value: k, checked: [].concat(v).map(String).includes(String(k)) }), h('span', {}, t, extra && h('small', {}, extra)))))
  const q = (titulo, ajuda, ...c) => h('fieldset', { className: 'pergunta' }, h('legend', {}, titulo), h('p', { className: 'fraco' }, ajuda), c)
  const n = (nome, v, min, max, rot) => h('input', { type: 'number', name: nome, value: v, min, max, required: true, 'aria-label': rot })
  const comecar = h('button', { className: 'forte' }, icone(I.radar), 'Começar prospecção')
  const f = h('form', { onsubmit: e => { e.preventDefault(); const x = new FormData(f), d = { ...Object.fromEntries(x), nichos: x.getAll('nichos') }
    const ir = () => comBotao(comecar, 'Abrindo o Instagram…', async () => { await api('prospectar', d); localStorage.prospeccao = JSON.stringify(d); await olhar(); mostrar() })
    if (L.hoje >= 40) janela(false, h('h2', { id: 'janela-titulo' }, 'Melhor deixar para amanhã'), h('p', { className: 'fraco' }, `Hoje já foram abertos ${L.hoje} perfis. Passar disso aumenta o risco de o Instagram limitar sua conta.`), h('div', { className: 'botoes' }, h('button', { className: 'forte', onclick: fechar }, 'Deixar para amanhã'), h('button', { onclick: () => { fechar(); ir() } }, 'Prospectar mesmo assim')))
    else ir() } },
    h('div', { className: 'perguntas' },
      (() => { const x = q('Qual nicho você quer prospectar?', 'Pode marcar mais de um. O formato é sempre alguém falando para a câmera.', escolhas('checkbox', 'nichos', E.nichos.map(k => [k.id, k.nome, k.prioridade && 'prioridade']), g.nichos), h('p', {}), h('label', {}, 'Outro nicho', h('input', { name: 'nicho_livre', value: g.nicho_livre, maxLength: 80, placeholder: 'Ex.: donos de academia, terapeutas de casal' }))); x.classList.add('toda'); return x })(),
      q('Quantos seguidores, mais ou menos?', 'Perfis pequenos costumam ainda não ter editor.', h('div', { className: 'ate' }, n('min', g.min, 1, 5e6, 'Mínimo de seguidores'), 'a', n('max', g.max, 2, 5e6, 'Máximo de seguidores'))),
      q('Quantos leads você quer?', 'Só entram os que passam na nota, então pode vir menos.', escolhas('radio', 'meta', [[5, '5'], [10, '10'], [15, '15'], [20, '20']], g.meta)),
      q('De qual país?', 'O app confirma em “Sobre esta conta”.', h('select', { name: 'pais', 'aria-label': 'País' }, opcoes(Object.entries(E.paises), g.pais))),
      q('Quem?', 'Pelo nome, pela bio ou pelos vídeos.', escolhas('radio', 'publico', [['homens', 'Homens'], ['mulheres', 'Mulheres'], ['todos', 'Todos']], g.publico)),
      q('Quantos vídeos por semana, no mínimo?', 'Quem posta sempre precisa mais de editor.', escolhas('radio', 'semana', [[1, '1'], [2, '2'], [3, '3'], [5, '5']], g.semana)),
      q('Quantos perfis abrir nesta rodada?', 'Até 40, para proteger sua conta do Instagram.', escolhas('radio', 'limite', [[15, '15'], [30, '30'], [40, '40']], g.limite))),
    h('p', {}), h('div', { className: 'disparar' }, h('div', {}, h('b', {}, 'O app só olha os perfis'), h('div', { className: 'meta' }, `Ele nunca segue, curte nem manda DM. Hoje: ${plural(L.hoje, 'perfil aberto', 'perfis abertos')}.`)), comecar))
  return [vivo, !E.janela && h('p', { className: 'aviso' }, 'A prospecção só funciona dentro do aplicativo de Windows, porque usa o Instagram que abre nele.'), f]
}
const ROTULO = { novo: 'Novos', enviada: 'DM enviada', respondeu: 'Responderam', negociando: 'Negociando', cliente: 'Clientes', sem_interesse: 'Sem interesse' }
let filtro = 'novo'
async function leads() {
  const L = (await api('leads')).leads
  const salvar = async () => { const d = await api('exportar', { onde: E.drive.conectado ? 'drive' : 'pc' }); if (d.link) { window.open(d.link, '_blank', 'noopener'); recado('Planilha criada no seu Google Drive.') } else recado('Planilha salva em ' + d.arquivo) }
  const importar = async () => { const p = await escolher('csv'); if (p) { const r = await api('importar', { caminho: p }); recado(r.n ? plural(r.n, 'lead importado.', 'leads importados.') : 'Nenhum lead novo nessa planilha.'); mostrar() } }
  const topo = h('div', { className: 'topo' }, h('p', { className: 'fraco' }, 'Assista ao vídeo citado antes de mandar: o elogio foi escrito pela legenda do post.'), h('div', { className: 'botoes' }, botao('Importar planilha', importar, { espera: 'Escolha na janela…' }), L.length ? botao(E.drive.conectado ? 'Salvar no Google Planilhas' : 'Salvar planilha', salvar) : null))
  const funil = h('div', { className: 'funil' }, Object.entries(ROTULO).map(([k, t]) => h('a', { href: '#leads', 'aria-current': k === filtro ? 'true' : null, onclick: e => { e.preventDefault(); filtro = k; mostrar() } }, h('b', {}, L.filter(l => l.status === k).length), t)))
  const ls = L.filter(l => l.status === filtro).sort((a, b) => b.nota - a.nota)
  return [topo, funil, ls.length ? h('div', { className: 'leads' }, ls.map(cartaoLead)) : h('div', { className: 'painel vazio' }, h('p', {}, L.length ? 'Nenhum lead nesta situação.' : 'Seus leads aparecem aqui depois da primeira prospecção.'), !L.length && h('a', { className: 'botao forte', href: '#prospeccao' }, 'Começar prospecção'))]
}
function cartaoLead(l) {
  const dm = h('textarea', { 'aria-label': 'DM para @' + l.perfil, maxLength: 800, onchange: () => api('lead', { id: l.id, dm: dm.value }).catch(e => recado(e.message)) }, l.dm || ''), link = `https://www.instagram.com/${l.perfil}/`
  const mudar = async s => { await api('lead', { id: l.id, status: s }); mostrar() }
  return h('article', { className: 'lead' }, h('div', { className: 'cab' }, h('div', { className: 'nota', flex: 'none', title: 'Nota de 0 a 10' }, svg('svg', { viewBox: '0 0 50 50', 'aria-hidden': 'true' }, svg('circle', { cx: 25, cy: 25, r: 22 }), svg('circle', { cx: 25, cy: 25, r: 22, 'stroke-dasharray': `${(l.nota || 0) * 13.82} 200` })), String(l.nota ?? '?')),
    h('div', {}, h('h3', {}, h('a', { href: link, target: '_blank', rel: 'noopener' }, '@' + l.perfil)), h('span', { className: 'meta' }, l.nicho))),
    h('div', { className: 'etiquetas' }, [numero(l.seguidores) + ' seguidores', l.reels30 && l.reels30 + ' Reels em 30 dias', l.pais, l.nota === 6 && 'reserva'].filter(Boolean).map(x => h('span', { title: x === l.pais ? l.sinal : null }, x))),
    h('p', { className: 'meta' }, l.motivo), dm,
    h('div', { className: 'botoes' }, botao('Copiar DM e abrir perfil', async () => { await copiar(dm.value, 'DM copiada. É só colar no Direct.'); window.open(link, '_blank', 'noopener') }, { classe: l.status === 'novo' ? 'forte pequeno' : 'pequeno' }), l.video && h('a', { className: 'botao pequeno', href: l.video, target: '_blank', rel: 'noopener' }, 'Vídeo citado')),
    h('div', { className: 'botoes' }, l.status === 'novo' ? botao('Marcar como enviada', () => mudar('enviada'), { classe: 'pequeno' }) : l.status !== 'sem_interesse' ? botao(l.cliente_id ? 'Abrir cliente' : 'Virou cliente', async () => { const r = await api('lead-cliente', { id: l.id }); E = null; location.hash = 'cliente/' + r.cliente }, { classe: 'pequeno' }) : null,
      soIcone('Apagar lead', I.lixo, async () => confirmar(`Apagar @${l.perfil}?`, 'Ele não volta a aparecer nas próximas rodadas.', 'Apagar', async () => { await api('apagar-lead', { id: l.id }); mostrar() })),
      h('select', { 'aria-label': 'Situação', onchange: e => mudar(e.target.value).catch(x => recado(x.message)) }, opcoes([['novo', 'Novo'], ['enviada', 'DM enviada'], ['respondeu', 'Respondeu'], ['negociando', 'Negociando'], ['cliente', 'Virou cliente'], ['sem_interesse', 'Sem interesse']], l.status))))
}

/* ---------- Ajustes ---------- */
function drive() {
  const d = E.drive, site = (u, t) => h('a', { href: u, target: '_blank', rel: 'noopener' }, t)
  if (d.conectado) return h('section', { className: 'painel estreito form' }, h('div', { className: 'topo' }, h('div', {}, h('h2', {}, 'Google Drive'), h('span', { className: 'meta bom' }, 'Conectado' + (d.conta ? ' em ' + d.conta : ''))), botao('Desconectar', async () => { await api('drive-sair', {}); recarregar() }, { classe: 'leve' })),
    h('label', { className: 'marcar' }, h('input', { type: 'checkbox', checked: E.ajustes.drive_auto, onchange: e => api('ajustes', { drive_auto: e.target.checked }).then(() => recado('Salvo.')) }), h('span', {}, h('b', {}, 'Enviar assim que o vídeo ficar pronto'), 'Vai para a pasta Vulto for Editors, separado por cliente. Só você vê, até copiar o link para o cliente.')))
  const passo = d.registro ? 2 : 1, usar = c => async () => { const p = c ? { usar: true } : { caminho: await escolher('json') }; if (c || p.caminho) { await api('drive-registro', p); recado('Registro guardado, criptografado neste computador.'); recarregar() } }
  const li = (n, t, ...c) => h('li', { className: n === passo || (passo === 2 && n === 3) ? 'agora' : n < passo ? 'feito' : '' }, h('b', {}, n < passo ? '✓' : n), h('div', {}, h('h3', {}, t), (n === passo || (passo === 2 && n === 3)) && c))
  return h('section', { className: 'painel estreito' }, h('h2', {}, 'Conectar o Google Drive'), h('p', { className: 'fraco' }, 'Uma vez só e de graça. Se alguma página pedir cartão, pare. O app só enxerga os arquivos que ele mesmo criou.'), h('ol', { className: 'etapas' },
    li(1, 'Registro no Google', d.achado ? h('p', {}, 'Achei na pasta Downloads o registro que você já fez para o Vulto. Ele serve aqui também.') : h('p', {}, 'Abra o ', site('https://console.cloud.google.com/auth/overview/personal', 'Google Cloud'), ', use o nome Vulto for Editors e baixe o arquivo JSON no fim.'),
      h('div', { className: 'botoes' }, d.achado && botao('Usar o registro do Vulto', usar(true), { classe: 'forte' }), botao('Escolher o arquivo', usar(false), { espera: 'Escolha na janela…' }))),
    li(2, 'Ativar o Google Drive', h('p', {}, 'A página abre no lugar certo. Confirme, clique em Ativar e volte.'), h('a', { className: 'botao', href: d.ativar, target: '_blank', rel: 'noopener' }, 'Abrir e ativar')),
    li(3, 'Entrar com a sua conta', h('p', {}, 'O login abre no seu navegador. Escolha a conta e deixe a permissão marcada.'), botao('Conectar', async () => { await api('drive-conectar', {}); recado('Continue no navegador que abriu.'); esperar() }, { classe: 'forte' }))))
}
let espera
function esperar() { clearInterval(espera); const fim = Date.now() + 6e5; espera = setInterval(async () => { if (Date.now() > fim) return clearInterval(espera); try { const e = await api('estado'); if (e.drive.conectado) { clearInterval(espera); E = e; recado('Google Drive conectado.'); mostrar() } } catch {} }, 3000) }
const recarregar = () => { E = null; mostrar() }
function ajustes() {
  const a = E.ajustes, tem = (ok, t, d) => h('li', {}, h('div', {}, h('h3', {}, t), h('span', { className: 'meta' }, d)), h('b', { className: ok ? 'bom' : 'ruim' }, ok ? 'Pronto' : 'Falta'))
  const guardar = d => api('ajustes', d).then(() => { recado('Salvo.'); return true }).catch(e => recado(e.message))
  return [drive(), h('section', { className: 'painel estreito form' }, h('h2', {}, 'Edição'),
    h('div', {}, h('label', {}, 'Pasta de entregas'), h('div', { className: 'pastinha' }, icone(I.pasta), h('span', {}, a.entregas), botao('Trocar', async () => { const p = await escolher('pasta', a.entregas); if (p) { await api('ajustes', { entregas: p }); recarregar() } }, { classe: 'pequeno', espera: 'Escolha na janela…' }))),
    h('label', {}, 'Quem edita', h('select', { onchange: e => guardar({ modelo: e.target.value }) }, opcoes([['sonnet', 'Claude Sonnet (gasta menos do seu plano)'], ['opus', 'Claude Opus (mais caprichado, gasta bem mais)']], a.modelo))),
    h('label', {}, 'Seu nome na mensagem para o cliente', h('input', { value: a.assinatura, maxLength: 80, placeholder: 'Ex.: Nick', onchange: e => guardar({ assinatura: e.target.value }) }))),
  h('section', { className: 'painel estreito form' }, h('h2', {}, 'Avisos de entrega'),
    h('div', { className: 'linha' }, h('label', {}, 'Quando avisar', h('select', { onchange: e => guardar({ aviso_antes: +e.target.value }) }, opcoes(Object.entries(ANTES), E.aviso.antes))), h('label', {}, 'Horário', h('input', { type: 'time', value: E.aviso.hora, required: true, onchange: e => e.target.value && guardar({ aviso_hora: e.target.value }) }))),
    h('label', { className: 'marcar' }, h('input', { type: 'checkbox', checked: E.aviso.windows, disabled: !E.aviso.app, onchange: async e => { const c = e.target; if (!await guardar({ com_windows: c.checked })) c.checked = !c.checked } }), h('span', {}, h('b', {}, 'Abrir junto com o Windows'), 'O app liga escondido, perto do relógio. Sem isso, o aviso só chega nos dias em que você abrir o Vulto for Editors.')),
    h('div', { className: 'botoes' }, botao('Testar o aviso', async () => { await api('aviso-teste', {}); recado('O aviso aparece em alguns segundos, no canto da tela.') }))),
  h('section', { className: 'painel estreito' }, h('h2', {}, 'Instagram da prospecção'), h('p', { className: 'fraco' }, 'O login fica só neste computador. Prefira uma conta secundária: o Instagram não gosta de programas olhando perfis e pode limitar a conta.'), h('div', { className: 'botoes' }, botao('Abrir o Instagram aqui ao lado', () => api('instagram', { aberto: true })), botao('Fechar', () => api('instagram', { aberto: false }), { classe: 'leve' }))),
  h('section', { className: 'painel estreito' }, h('h2', {}, 'Ferramentas'), h('ul', { className: 'itens' }, tem(E.claude, 'Claude Code', 'Edita e avalia, com o login do seu plano'), tem(E.skill, 'Skill vortex-edicao', 'As regras de edição'), tem(E.ffmpeg, 'FFmpeg', 'Corta e monta os vídeos'), tem(E.node, 'Node', 'Desenha os motions')))]
}

/* ---------- Calendário de entregas ---------- */
const C = { mes: null, dia: null, texto: '', edita: null } // o que está na tela; o rascunho não se perde ao trocar de dia
const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
const doIso = s => { const [a, m, d] = s.split('-').map(Number); return new Date(a, m - 1, d) }
const maiuscula = t => t[0].toUpperCase() + t.slice(1)
const porExtenso = (s, o) => maiuscula(doIso(s).toLocaleDateString('pt-BR', o))
async function calendario() {
  const raiz = h('div', { className: 'agenda' })
  const primeira = await api('lembretes'), av = primeira.aviso
  let ls = primeira.lembretes
  const agora = iso(new Date())
  if (C.aberto !== agora && !C.texto) Object.assign(C, { aberto: agora, dia: agora, mes: agora.slice(0, 7), edita: null }) // virou o dia: volta para hoje
  const mudar = async (rota, corpo) => { await api(rota, corpo); ls = (await api('lembretes')).lembretes; desenhar() }
  const irPara = (dia, foco) => { if (C.edita) { C.edita = null; C.texto = '' } C.dia = dia; C.mes = dia.slice(0, 7); desenhar(foco) }
  const virar = n => { const d = doIso(C.mes + '-01'); d.setMonth(d.getMonth() + n); C.mes = iso(d).slice(0, 7); desenhar(n < 0 ? '.mes-antes' : '.mes-depois') }
  function desenhar(foco) {
    const hoje = iso(new Date()), primeiro = doIso(C.mes + '-01'), dias = [], d = new Date(primeiro)
    d.setDate(1 - primeiro.getDay())
    do { dias.push(iso(d)); d.setDate(d.getDate() + 1) } while (dias.length % 7 || iso(d).slice(0, 7) === C.mes)
    const doDia = s => ls.filter(l => l.dia === s), classe = l => l.feito ? 'feito' : l.dia < hoje ? 'atrasado' : ''
    const celula = s => { const x = doDia(s), abertos = x.filter(l => !l.feito).length
      return h('button', { type: 'button', className: `dia${s.slice(0, 7) !== C.mes ? ' fora' : ''}${s === hoje ? ' hoje' : ''}`, 'aria-pressed': String(s === C.dia), 'aria-label': porExtenso(s, { day: 'numeric', month: 'long' }) + (s === hoje ? ', hoje' : '') + (x.length ? `, ${plural(x.length, 'lembrete', 'lembretes')}, ${abertos} a entregar` : ''), onclick: () => irPara(s, '#lembrete') },
        h('b', {}, +s.slice(8)), x.slice(0, 2).map(l => h('span', { className: classe(l) }, l.texto)), x.length > 2 && h('small', {}, `+${x.length - 2}`)) }
    const linha = l => h('li', { className: classe(l) },
      h('input', { type: 'checkbox', checked: !!l.feito, 'aria-label': 'Entregue: ' + l.texto, onchange: e => mudar('lembrete', { id: l.id, feito: e.target.checked }).catch(x => recado(x.message)) }), h('p', { className: 'quebras' }, l.texto),
      soIcone('Editar lembrete', I.lapis, async () => { C.edita = l.id; C.texto = l.texto; desenhar('#lembrete') }),
      soIcone('Apagar lembrete', I.lixo, async () => confirmar('Apagar este lembrete?', l.texto, 'Apagar', async () => { if (C.edita === l.id) { C.edita = null; C.texto = '' } await mudar('apagar-lembrete', { id: l.id }) })))
    const campo = h('textarea', { id: 'lembrete', maxLength: 500, placeholder: 'Ex.: entregar 2 vídeos do Greg', oninput: e => { C.texto = e.target.value }, onkeydown: e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); f.requestSubmit() } } }, C.texto)
    const outroDia = C.edita && h('input', { type: 'date', value: C.dia, required: true })
    const f = h('form', { className: 'form', onsubmit: async e => {
      e.preventDefault(); if (!C.texto.trim()) return recado('Escreva o lembrete.')
      const dia = outroDia ? outroDia.value : C.dia
      try { await api('lembrete', { ...(C.edita && { id: C.edita }), dia, texto: C.texto }); C.texto = ''; C.edita = null; ls = (await api('lembretes')).lembretes; irPara(dia, '#lembrete') } catch (x) { recado(x.message) }
    } }, h('label', {}, C.edita ? 'Mudar o lembrete' : 'Novo lembrete', campo), outroDia && h('label', {}, 'Dia da entrega', outroDia),
      h('div', { className: 'botoes' }, h('button', { className: 'forte' }, C.edita ? 'Salvar mudança' : 'Salvar lembrete'), C.edita && h('button', { type: 'button', onclick: () => irPara(C.dia, '#lembrete') }, 'Cancelar')))
    const abertos = ls.filter(l => !l.feito), meus = doDia(C.dia)
    raiz.replaceChildren(h('section', { 'aria-label': 'Calendário' },
      h('div', { className: 'topo' }, h('h1', { 'aria-live': 'polite' }, porExtenso(C.mes + '-01', { month: 'long', year: 'numeric' })), h('div', { className: 'botoes' }, h('button', { type: 'button', onclick: () => irPara(hoje) }, 'Hoje'),
        h('button', { type: 'button', className: 'mes-antes', title: 'Mês anterior', 'aria-label': 'Mês anterior', onclick: () => virar(-1) }, icone(I.antes)), h('button', { type: 'button', className: 'mes-depois', title: 'Próximo mês', 'aria-label': 'Próximo mês', onclick: () => virar(1) }, icone(I.depois)))),
      h('div', { className: 'semana', 'aria-hidden': 'true' }, ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'].map(x => h('span', {}, x))), h('div', { className: 'mes' }, dias.map(celula))),
    h('aside', {}, h('section', { className: 'painel' }, h('h2', {}, porExtenso(C.dia, { weekday: 'long', day: 'numeric', month: 'long' })), meus.length > 0 && h('ul', { className: 'lembretes' }, meus.map(linha)), f),
      abertos.length > 0 && h('section', { className: 'painel' }, h('h2', {}, 'A entregar'), h('ul', { className: 'proximos' }, abertos.slice(0, 6).map(l => h('li', {}, h('button', { type: 'button', className: classe(l), onclick: () => irPara(l.dia) }, h('b', {}, l.dia < hoje ? `Atrasado, ${l.dia.slice(8)}/${l.dia.slice(5, 7)}` : l.dia === hoje ? 'Hoje' : `${l.dia.slice(8)}/${l.dia.slice(5, 7)}`), h('span', {}, l.texto))))), abertos.length > 6 && h('p', { className: 'meta' }, `e mais ${abertos.length - 6}`)),
      h('p', { className: 'meta' }, av.antes ? `O Windows avisa ${ANTES[av.antes]}, às ${av.hora}. ` : 'Os avisos estão desligados. ', h('a', { href: '#ajustes' }, 'Mudar'))))
    if (foco) { const e = raiz.querySelector(foco); e.focus(); if (e === campo) e.setSelectionRange(e.value.length, e.value.length) }
  }
  desenhar()
  return raiz
}

/* ---------- Lembretes por voz ---------- */
const ANTES = { 0: 'Não avisar', 1: '1 dia antes', 2: '2 dias antes', 3: '3 dias antes', 7: '1 semana antes' }
const abasC = atual => h('div', { className: 'abas' }, [['calendario', 'Mês'], ['voz', 'Por voz']].map(([k, t]) => h('a', { href: '#' + k, 'aria-current': k === atual ? 'page' : null }, t)))
const V = { fase: 'parado', ouvido: '', itens: [], aviso: '', largar: null } // o que já foi falado continua aqui ao trocar de aba
const LIMITE_FALA = 120
function porVoz() {
  const raiz = h('div', { className: 'voz estreito' })
  const ir = (fase, foco) => { V.fase = fase; if (!raiz.isConnected) return location.hash === '#voz' && mostrar(); desenhar(); raiz.querySelector(foco || 'button.forte')?.focus() }
  const parado = () => V.itens.length ? 'conferir' : 'parado'

  async function gravar() {
    await api('voz-preparar', {}) // já vai acordando quem ouve, enquanto a pessoa fala
    let fluxo
    try { fluxo = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } }) } catch (e) {
      throw Error(e.name === 'NotFoundError' ? 'Não encontrei nenhum microfone neste computador.' : e.name === 'NotReadableError' ? 'Outro programa está usando o microfone. Feche-o e tente de novo.' : 'O microfone está bloqueado. Libere em Configurações do Windows, Privacidade e segurança, Microfone.')
    }
    if (!raiz.isConnected) return fluxo.getTracks().forEach(t => t.stop()) // mudou de tela enquanto o microfone ligava
    const som = new AudioContext(), escuta = som.createAnalyser(), pedacos = [], rec = new MediaRecorder(fluxo, { mimeType: 'audio/webm;codecs=opus', audioBitsPerSecond: 32000 })
    escuta.fftSize = 1024; som.createMediaStreamSource(fluxo).connect(escuta)
    let serve = false, quadro, limite
    const parar = usar => { serve = usar; if (rec.state !== 'inactive') rec.stop() }
    rec.ondataavailable = e => pedacos.push(e.data)
    rec.onstop = () => { cancelAnimationFrame(quadro); clearTimeout(limite); fluxo.getTracks().forEach(t => t.stop()); som.close(); V.largar = null; if (serve) escrever(new Blob(pedacos)); else ir(parado()) }
    V.largar = () => parar(false)
    rec.start(500); limite = setTimeout(parar, LIMITE_FALA * 1000, true)

    // a fala vira um clipe na linha do tempo, como num editor
    const faixa = h('canvas', { className: 'faixa', role: 'img', 'aria-label': 'Som do microfone' }), conta = h('b', { className: 'conta-tempo' }, '0:00'), inicio = performance.now(), dados = new Float32Array(escuta.fftSize), barras = []
    V.fase = 'gravando'
    raiz.replaceChildren(...topo(), h('section', { className: 'painel gravador' }, h('div', { className: 'diz' }, h('span', { className: 'no-ar' }, h('i', { className: 'pulso' }), 'Ouvindo'), conta), faixa,
      h('div', { className: 'botoes' }, h('button', { type: 'button', className: 'forte', onclick: () => parar(true) }, icone(I.certo), 'Terminei de falar'), h('button', { type: 'button', onclick: () => parar(false) }, 'Cancelar'))))
    raiz.querySelector('.forte').focus()
    const cor = getComputedStyle(document.documentElement).getPropertyValue('--prata').trim()
    const pintar = agora => {
      quadro = requestAnimationFrame(pintar)
      const s = (agora - inicio) / 1000, r = devicePixelRatio, L = faixa.clientWidth * r, A = faixa.clientHeight * r
      conta.textContent = tempo(Math.floor(s))
      escuta.getFloatTimeDomainData(dados)
      const forca = Math.min(1, Math.sqrt(dados.reduce((a, x) => a + x * x, 0) / dados.length) * 7), n = Math.floor(s * 18)
      if (barras.length > n) barras[barras.length - 1] = Math.max(barras.at(-1), forca); while (barras.length <= n) barras.push(barras.length < n ? 0 : forca)
      if (faixa.width !== L) { faixa.width = L; faixa.height = A }
      const c = faixa.getContext('2d'), passo = 5 * r, cabem = Math.floor(L / passo) - 1, v = barras.slice(-cabem)
      c.clearRect(0, 0, L, A); c.fillStyle = cor
      v.forEach((b, i) => { const a = Math.max(3 * r, b * A * .84); c.beginPath(); c.roundRect(i * passo, (A - a) / 2, 3 * r, a, 1.5 * r); c.fill() })
      c.fillStyle = '#fff'; c.fillRect(v.length * passo, 0, 2 * r, A)
    }
    quadro = requestAnimationFrame(pintar)
  }

  async function escrever(gravacao) {
    try {
      ir('escrevendo')
      const som = await new Promise((s, n) => { const l = new FileReader(); l.onload = () => s(l.result.split(',')[1]); l.onerror = n; l.readAsDataURL(gravacao) })
      const { texto } = await api('voz-ouvir', { som })
      if (!texto) throw Error('Não ouvi nenhuma palavra. Fale mais perto do microfone e tente de novo.')
      V.ouvido = texto; ir('entendendo')
      const r = await api('voz-entender', { texto })
      V.itens.push(...r.itens); V.aviso = r.itens.length ? r.aviso : 'Não achei nenhuma entrega no que você falou. Diga o que vai entregar e o dia.'
      ir(parado(), V.itens.some(x => !x.dia) ? 'input:invalid' : null)
    } catch (e) { V.aviso = ''; ir(parado()); recado(e.message) }
  }

  const topo = () => [h('div', { className: 'topo' }, h('h1', {}, V.fase === 'conferir' ? 'Confira antes de salvar' : 'Fale as suas entregas'))]
  const ligar = (rotulo, classe) => botao(rotulo, gravar, { classe, ic: I.voz, espera: 'Ligando o microfone…' })
  function desenhar() {
    if (V.fase === 'gravando') V.fase = parado()
    const ouvido = V.ouvido && h('blockquote', { className: 'ouvido' }, h('span', { className: 'meta' }, 'Você disse'), h('p', {}, V.ouvido)), aviso = V.aviso && h('p', { className: 'ambar', role: 'status' }, V.aviso)
    if (V.fase === 'escrevendo' || V.fase === 'entendendo') return raiz.replaceChildren(...topo(), h('section', { className: 'painel gravador' }, V.fase === 'entendendo' && ouvido, h('p', { className: 'no-ar', role: 'status' }, h('i', { className: 'pulso' }), V.fase === 'escrevendo' ? 'Escrevendo o que você falou…' : 'Achando as datas…')))
    if (V.fase === 'parado') return raiz.replaceChildren(...topo(), h('section', { className: 'painel gravador' }, ouvido, aviso, h('p', {}, 'Diga o que precisa entregar e o dia. Pode falar várias entregas de uma vez.'), h('p', { className: 'fraco' }, '“Sexta entrego dois vídeos do Greg, e dia 5 de janeiro o reels da Dana.”'), h('div', { className: 'botoes' }, ligar('Começar a falar', 'forte grande'))))
    const f = h('form', { className: 'painel form', onsubmit: async e => {
      e.preventDefault()
      await comBotao(f.querySelector('.forte'), 'Salvando…', async () => {
        await api('lembretes-varios', { itens: V.itens.map(({ dia, texto }) => ({ dia, texto })) })
        const dia = V.itens.map(x => x.dia).sort()[0], n = V.itens.length
        Object.assign(V, { fase: 'parado', ouvido: '', itens: [], aviso: '' }); Object.assign(C, { aberto: iso(new Date()), dia, mes: dia.slice(0, 7), edita: null })
        recado(n === 1 ? 'Lembrete salvo no calendário.' : `${n} lembretes salvos no calendário.`); location.hash = 'calendario'
      })
    } }, ouvido, aviso, h('ul', { className: 'falados' }, V.itens.map((x, i) => {
      const semana = h('span', { className: 'meta' }), dizer = () => { semana.textContent = x.dia ? maiuscula(doIso(x.dia).toLocaleDateString('pt-BR', { weekday: 'long' })) : 'Escolha o dia' }
      dizer()
      return h('li', {}, h('div', {}, h('input', { type: 'date', value: x.dia || '', required: true, 'aria-label': 'Dia da entrega', onchange: e => { x.dia = e.target.value; dizer() } }), semana),
        h('div', {}, h('input', { value: x.texto, required: true, maxLength: 500, 'aria-label': 'Lembrete', oninput: e => { x.texto = e.target.value } }), x.duvida && h('span', { className: 'meta ambar' }, x.duvida)),
        soIcone('Tirar da lista', I.x, async () => { V.itens.splice(i, 1); if (!V.itens.length) V.ouvido = V.aviso = ''; ir(parado()) }))
    })), h('div', { className: 'botoes' }, h('button', { className: 'forte' }, V.itens.length > 1 ? `Salvar ${V.itens.length} lembretes` : 'Salvar lembrete'), ligar('Falar mais'), h('button', { type: 'button', className: 'leve', onclick: () => { Object.assign(V, { itens: [], ouvido: '', aviso: '' }); ir('parado') } }, 'Descartar')))
    raiz.replaceChildren(...topo(), f)
  }
  desenhar()
  return raiz
}

/* ---------- Dispositivos: o celular ligado direto a este PC ---------- */
const abasA = atual => h('div', { className: 'abas' }, [['ajustes', 'Geral'], ['dispositivos', 'Dispositivos']].map(([k, t]) => h('a', { href: '#' + k, 'aria-current': k === atual ? 'page' : null }, t)))
async function dispositivos() {
  const raiz = h('div', { className: 'estreito' })
  let d = await api('dispositivos'), antes = '', relogio
  const fazer = async (rota, corpo = {}) => { d = await api(rota, corpo); desenhar() }
  const olharPedido = () => { clearTimeout(relogio); relogio = setTimeout(async () => { if (!raiz.isConnected) return; const tinha = d.aparelhos.length; try { d = await api('dispositivos') } catch {} if (d.aparelhos.length > tinha) recado(`${d.aparelhos.at(-1).nome} conectado.`); desenhar() }, 1000) }
  function desenhar() {
    if (d.falta || d.pedido) olharPedido()
    const agora = JSON.stringify([d.pedido, !!d.falta, d.liberado, d.aparelhos.map(a => a.id)]), conta = raiz.querySelector('.falta')
    if (agora === antes) { if (conta) conta.textContent = tempo(d.falta); return } // não mexe nos botões enquanto a pessoa decide
    antes = agora
    const conectar = d.pedido ? h('section', { className: 'painel form', role: 'alert' }, h('h2', {}, `${d.pedido.nome} quer se conectar`), h('p', {}, 'O celular está mostrando este mesmo número?'), h('b', { className: 'numero' }, d.pedido.numero.slice(0, 3) + ' ' + d.pedido.numero.slice(3)),
        h('div', { className: 'botoes' }, botao('Sim, conectar', async () => { const n = d.pedido.nome; await fazer('dispositivo-responder', { aceitar: true, numero: d.pedido.numero }); recado(`${n} conectado.`) }, { classe: 'forte' }), botao('Não, recusar', () => fazer('dispositivo-responder', { aceitar: false, numero: d.pedido.numero }), { classe: 'perigo' })))
      : d.falta ? h('section', { className: 'painel form' }, h('div', { className: 'diz' }, h('span', { className: 'no-ar' }, h('i', { className: 'pulso' }), 'Esperando o celular'), h('b', { className: 'conta-tempo falta' }, tempo(d.falta))),
        h('p', {}, 'No celular, no mesmo Wi-Fi deste PC, abra o Vulto e toque em Conectar ao PC.'), d.enderecos.length && h('p', { className: 'meta' }, `Se ele não achar este PC sozinho, digite lá: ${d.enderecos[0]}`), h('div', { className: 'botoes' }, botao('Cancelar', () => fazer('dispositivo-cancelar'))))
      : h('section', { className: 'painel form' }, h('div', {}, h('h2', {}, 'Vulto no celular'), h('p', { className: 'fraco' }, 'Veja o andamento, mande vídeos para a fila e marque as entregas pelo celular. Ele fala direto com este PC, sem login e sem nenhum site no meio.')),
        h('div', { className: 'botoes' }, botao('Conectar novo dispositivo', () => fazer('dispositivo-novo'), { classe: 'forte', ic: I.celular, espera: 'Se o Windows perguntar, escolha Sim…' })), h('p', { className: 'meta' }, 'Na primeira vez, o Windows pede a sua permissão para o celular alcançar este PC pelo Wi-Fi.'))
    const fora = d.enderecos.some(e => e.startsWith('100.'))
    raiz.replaceChildren(conectar, d.aparelhos.length > 0 && h('section', { className: 'painel' }, h('h2', {}, 'Conectados'), !d.liberado && h('div', { className: 'aviso' }, h('span', {}, 'O Windows não está deixando o celular alcançar este PC.'), botao('Liberar', () => fazer('dispositivo-liberar'), { classe: 'pequeno', espera: 'Escolha Sim na pergunta do Windows…' })), h('ul', { className: 'itens' }, d.aparelhos.map(a => h('li', {}, h('div', {}, h('h3', {}, a.nome), h('span', { className: 'meta' }, Date.now() / 1000 - a.visto_em < 60 ? 'Usando agora' : 'Visto ' + quando(a.visto_em))),
      h('button', { type: 'button', className: 'pequeno', onclick: () => confirmar(`Desconectar ${a.nome}?`, 'Ele para de ver e comandar este PC na hora. Para voltar, é só conectar de novo.', 'Desconectar', () => fazer('dispositivo-tirar', { id: a.id })) }, 'Desconectar'))))) || '',
      h('details', { className: 'painel' }, h('summary', {}, 'Usar fora de casa'), h('p', {}, fora ? 'O Tailscale está ligado neste PC. Com ele ligado no celular também, o Vulto funciona na rua.' : 'Na rua, o celular não alcança o PC. Você ainda pode marcar entregas nele: elas chegam aqui quando você voltar para o Wi-Fi.'),
        !fora && h('p', { className: 'fraco' }, 'Se quiser comandar de qualquer lugar, instale o Tailscale no PC e no celular. É gratuito e cria uma rede só sua, mas é um serviço de fora e pede uma conta. O Vulto percebe sozinho.')))
    raiz.querySelector('[role=alert] .forte')?.focus()
  }
  desenhar()
  return raiz
}

/* ---------- Navegação ---------- */
const MENU = [['edicao', 'Edição', I.corte, ['edicao', 'cliente', 'fila', 'prontos']], ['prospeccao', 'Prospecção', I.radar, ['prospeccao', 'leads']], ['calendario', 'Calendário', I.agenda, ['calendario', 'voz']], ['ajustes', 'Ajustes', I.ajuste, ['ajustes', 'dispositivos']]]
async function mostrar() {
  const [aba, sub] = (location.hash.slice(1) || 'edicao').split('/'), minha = ++vez, tela = $('#tela')
  $('#menu').replaceChildren(...MENU.map(([k, t, i, l]) => h('a', { href: '#' + k, 'aria-current': l.includes(aba) ? 'page' : null }, icone(i), t)))
  let partes
  try {
    if (!F) F = await api('fila')
    if (!E || ['edicao', 'ajustes', 'prospeccao'].includes(aba)) E = await api('estado')
    if (aba === 'cliente') partes = await cliente(+sub)
    else if (aba === 'fila') partes = [subabas('fila'), ...fila()]
    else if (aba === 'prontos') partes = [subabas('prontos'), ...prontos()]
    else if (aba === 'prospeccao') partes = [abasP('prospeccao'), ...await prospeccao()]
    else if (aba === 'leads') partes = [abasP('leads'), ...await leads()]
    else if (aba === 'calendario') partes = [abasC('calendario'), await calendario()]
    else if (aba === 'voz') partes = [abasC('voz'), porVoz()]
    else if (aba === 'ajustes') partes = [abasA('ajustes'), ...ajustes()]
    else if (aba === 'dispositivos') partes = [abasA('dispositivos'), await dispositivos()]
    else partes = [subabas('edicao'), ...clientes()]
  } catch (e) { partes = [h('div', { className: 'painel vazio' }, h('h2', {}, 'Não abriu'), h('p', { className: 'ruim' }, e.message), h('div', { className: 'botoes' }, h('button', { onclick: recarregar }, 'Tentar de novo'), h('a', { className: 'botao', href: '#edicao' }, 'Voltar')))] }
  if (minha !== vez) return // a pessoa já mudou de tela
  tela.replaceChildren(...partes.flat().filter(Boolean))
}
const marca = f => JSON.stringify([f.ligada, f.volta, f.espera, f.rodada, f.itens.map(t => [t.id, t.status, t.etapa, t.pct, t.detalhe, t.drive, t.drive_pct, t.publico, t.versao, t.ordem])])
async function olhar() {
  let novo
  try { novo = await api('fila') } catch { return false }
  const mudou = !F || marca(F) !== marca(novo), antes = F; F = novo
  const e = F.itens.find(t => t.status === 'editando'), r = F.rodada?.status === 'rodando' && F.rodada
  $('#vivo').replaceChildren(e || r ? h('a', { href: e ? '#fila' : '#prospeccao' }, h('i', { className: 'pulso' }), h('span', {}, e ? `Editando ${e.nome.slice(0, 34)}` : 'Prospectando')) : '')
  for (const t of F.itens) if (t.status === 'pronto' && antes?.itens.some(x => x.id === t.id && x.status === 'editando')) recado(`Pronto: ${t.nome}`)
  return mudou && antes
}
setInterval(async () => {
  const rodava = F?.rodada?.status === 'rodando', mudou = await olhar(), aba = location.hash.slice(1)
  if (!mudou) return
  if (['', 'edicao', 'fila', 'prontos'].includes(aba) && !$('#janela').open) mostrar()
  else if (aba === 'prospeccao') { if (rodava !== (F.rodada?.status === 'rodando')) mostrar(); else if ($('#rodada')?.firstChild) $('#rodada').replaceChildren(aoVivo(F.rodada)) }
}, 2500)
addEventListener('hashchange', () => { V.largar?.(); if ($('#janela').open) fechar(); mostrar(); scrollTo(0, 0) })
addEventListener('focus', () => { if (location.hash === '#calendario' && !C.texto && !$('#janela').open) mostrar() }) // o celular pode ter marcado uma entrega
mostrar().then(olhar)
