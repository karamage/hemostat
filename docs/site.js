;(() => {
  const one = (selector) => document.querySelector(selector)
  const all = (selector) => [...document.querySelectorAll(selector)]
  const lang = one('.lang')
  const menu = one('.menu')
  const nav = one('#nav')
  const steps = all('.steps button')
  const screens = all('.screen img')
  const modal = one('dialog')
  const zoom = one('.zoom')
  const picture = one('.zoom img')
  let step = 0

  const magnify = one('.magnify')
  // Normalized coordinates in the three 2880 x 1800 demo captures.
  const focusPoints = [
    [0.51, 0.33],
    [0.55, 0.4],
    [0.49, 0.79],
  ]
  function enlarge(value, [x, y] = focusPoints[step]) {
    zoom.classList.toggle('large', value)
    magnify.setAttribute('aria-pressed', String(value))
    if (value) {
      zoom.scrollLeft = picture.width * x - zoom.clientWidth / 2
      zoom.scrollTop = picture.height * y - zoom.clientHeight / 2
    }
  }
  magnify.onclick = () => enlarge(!zoom.classList.contains('large'))

  function showStep(index) {
    step = (index + steps.length) % steps.length
    steps.forEach((button, i) => {
      button.setAttribute('aria-expanded', String(step === i))
      button.closest('div').querySelector('p').hidden = step !== i
      screens[i].hidden = step !== i
    })
    const number = '0' + (step + 1)
    one('#progress').textContent = number + ' / 03'
    if (modal.open) {
      picture.src = screens[step].src
      picture.alt = screens[step].alt
      one('#slide-title').textContent = number + ' / ' + steps[step].lastElementChild.textContent
      one('.modal-foot p').textContent = one('.steps p:not([hidden])').textContent
      enlarge(zoom.classList.contains('large'))
    }
  }
  steps.forEach((button, i) => (button.onclick = () => showStep(i)))
  function demo(index) {
    modal.showModal()
    showStep(index)
    enlarge(innerWidth > 760)
  }
  one('.demo').onclick = (event) => {
    event.preventDefault()
    demo(0)
  }
  one('.screen').onclick = () => demo(step)
  one('.close').onclick = () => modal.close()
  modal.onclick = (event) => {
    if (event.target !== modal) return
    const { left, top, right, bottom } = modal.getBoundingClientRect()
    if (event.clientX < left || event.clientX > right || event.clientY < top || event.clientY > bottom)
      modal.close()
  }
  modal.onkeydown = (event) => {
    if (event.target === zoom.firstElementChild && zoom.classList.contains('large')) return
    if (event.key === 'ArrowLeft') showStep(step - 1)
    if (event.key === 'ArrowRight') showStep(step + 1)
  }
  all('.pager button').forEach((button, i) => (button.onclick = () => showStep(step + (i ? 1 : -1))))
  one('.zoom button').onclick = (event) => {
    const box = picture.getBoundingClientRect()
    const x = event.detail ? (event.clientX - box.left) / box.width : 0.5
    const y = event.detail ? (event.clientY - box.top) / box.height : 0.5
    enlarge(!zoom.classList.contains('large'), [x, y])
  }

  function toggleMenu(open) {
    nav.classList.toggle('open', open)
    menu.setAttribute('aria-expanded', String(open))
  }
  menu.onclick = (event) => {
    const open = !nav.classList.contains('open')
    toggleMenu(open)
    if (open && !event.detail) nav.querySelector('a').focus()
  }
  document.addEventListener('focusin', (event) => {
    if (!event.target.closest('header')) toggleMenu(false)
  })
  document.addEventListener('click', (event) => {
    if (!menu.contains(event.target)) toggleMenu(false)
  })
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && nav.classList.contains('open')) {
      toggleMenu(false)
      menu.focus()
    }
  })

  // Keep English in the HTML so the page also works without a build step.
  const translations = []
  for (const [key, attr] of [
    ['ja', 'textContent'],
    ['jaLabel', 'ariaLabel'],
    ['jaAlt', 'alt'],
  ]) {
    for (const node of all('[data-' + key.replace(/[A-Z]/g, (c) => '-' + c.toLowerCase()) + ']')) {
      const en = [...node.childNodes]
      const original = node[attr]
      translations.push((japanese) => {
        if (key === 'ja' && !japanese) node.replaceChildren(...en)
        else node[attr] = japanese ? node.dataset[key] : original
      })
    }
  }
  for (const link of all('[data-doc]')) {
    const en = link.href
    const ja =
      'https://github.com/karamage/hemostat/blob/main/README.ja.md' +
      (link.dataset.doc ? '#' + link.dataset.doc : '')
    translations.push((japanese) => (link.href = japanese ? ja : en))
  }
  for (const screen of screens) {
    const en = screen.getAttribute('src')
    translations.push((japanese) => (screen.src = japanese ? en.replace('images/', 'images/ja/') : en))
  }
  function language(locale) {
    document.documentElement.lang = locale
    translations.forEach((translate) => translate(locale === 'ja'))
    document.title =
      locale === 'ja'
        ? 'Hemostat — Blood 専用 AI ペネトレーションテスト'
        : 'Hemostat — AI penetration testing for Blood'
  }
  let preference = navigator.language.startsWith('ja') ? 'ja' : 'en'
  try {
    preference = localStorage.getItem('hemostat:language') || preference
  } catch {}
  language(preference === 'ja' ? 'ja' : 'en')
  lang.onclick = () => {
    const locale = document.documentElement.lang === 'ja' ? 'en' : 'ja'
    language(locale)
    try {
      localStorage.setItem('hemostat:language', locale)
    } catch {}
  }

  const copy = one('.command button')
  let reset
  copy.onclick = async () => {
    const code = one('code')
    const ja = document.documentElement.lang === 'ja'
    const status = one('.command span')
    clearTimeout(reset)
    try {
      await navigator.clipboard.writeText(code.textContent)
      copy.classList.add('done')
      status.textContent = ja ? 'コピーしました' : 'Copied'
    } catch {
      const range = document.createRange()
      range.selectNodeContents(code)
      const selection = window.getSelection()
      selection.removeAllRanges()
      selection.addRange(range)
      status.textContent = ja ? '選択範囲をコピーしてください' : 'Copy the selected text'
    }
    reset = setTimeout(() => {
      copy.classList.remove('done')
      status.textContent = ''
    }, 2500)
  }
})()
