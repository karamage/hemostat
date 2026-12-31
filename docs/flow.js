// A common pair of surface coordinates lets each particle travel between the
// three forms. Only the two endpoints of the current transition live on the GPU.
;(() => {
  const stage = document.querySelector('.specimen')
  const canvas = stage.querySelector('canvas')
  const poster = stage.querySelector('img')
  const back = document.querySelector('#back')
  const next = document.querySelector('#next')
  const motion = document.querySelector('#motion')
  const reduce = matchMedia('(prefers-reduced-motion: reduce)')
  const gl = canvas.getContext('webgl', { alpha: false, antialias: false, depth: false })
  let current = 0,
    paused = reduce.matches,
    active = false
  let frame,
    start,
    last,
    time = 0,
    transition = 1
  let dx = 0,
    dy = 0,
    x = 0,
    y = 0
  let update,
    draw,
    target = 0
  const dialog = document.querySelector('dialog')
  const compact = matchMedia('(max-width: 760px)')

  function setup() {
    const vs = `
      attribute vec3 from, to, seed;
      uniform float t, phase, size;
      uniform vec2 tilt;
      varying vec3 color;
      mat2 rot(float a) {
        float c=cos(a), s=sin(a);
        return mat2(c,s,-s,c);
      }
      void main() {
        float f=smoothstep(seed.z*.25,.75+seed.z*.25,phase);
        vec3 p=mix(from,to,f);
        float wave=sin(p.x*6.+t)*sin(p.y*4.-t*.54);
        p *= 1.+.018*wave;
        p.yz *= rot(.09*sin(.64*t)+tilt.y);
        p.xz *= rot(.14*sin(.53*t)+tilt.x);
        p.xy *= rot(.075*sin(.44*t));
        p.y += .024*sin(t*.87);
        float disperse=4.*f*(1.-f);
        p.xy *= rot(disperse*(.42+seed.x*.8));
        p += disperse*(seed-.5)*.46;
        float scatter=pow(seed.z,16.);
        p += (vec3(sin(t*.27+seed.x*106.),cos(t*.31+seed.y*103.),seed.x-.5))*scatter*.48;
        float depth=1./(1.-p.z*.17);
        gl_Position=vec4(p.xy*depth*.695,0.,1.);
        float light = smoothstep(-.76,.72,p.z*.94+.28*p.y-.13*p.x);
        float hot = pow(seed.y,4.);
        float energy = (.32+1.8*light)*(.48+hot*1.6);
        energy *= .85+.15*sin(seed.z*841.+t*2.);
        float particle = (1.48+.87*seed.x+hot*.22)*depth;
        gl_PointSize = max(1.,particle*size);
        color = vec3(1.,.03+hot*light*.36,.058+hot*light*.305)*energy;
      }`
    const fs = `
      precision mediump float;
      varying vec3 color;
      void main(){
        vec2 uv=gl_PointCoord*2.-1.;
        float r=dot(uv,uv);
        gl_FragColor=vec4(color*(exp(-3.*r)-.046),1.);
      }`
    const program = gl.createProgram()
    for (const [type, src] of [
      [gl.VERTEX_SHADER, vs],
      [gl.FRAGMENT_SHADER, fs],
    ]) {
      const shader = gl.createShader(type)
      gl.shaderSource(shader, src)
      gl.compileShader(shader)
      gl.attachShader(program, shader)
    }
    gl.linkProgram(program)
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return
    gl.useProgram(program)
    gl.enable(gl.BLEND)
    gl.blendFunc(gl.ONE, gl.ONE)
    const count = 225000
    const tau = Math.PI * 2
    const { cos, sin, pow } = Math
    let state = 713
    const rand = () => (state = (state * 16807) % 2147483647) / 2147483647
    function randomValues() {
      const data = new Float32Array(count * 3)
      for (let i = 0; i < data.length; i++) data[i] = rand()
      return data
    }
    const seeds = randomValues()
    const uv = randomValues()
    function surface(index) {
      const pts = new Float32Array(count * 3)
      for (let i = 0; i < pts.length; i += 3) {
        const u = uv[i] * tau,
          noise = uv[i + 2] - 0.5
        // Follow individual streamlines, interspersed with loose grains.
        const v = (i % 11 ? Math.floor(uv[i + 1] * 72) / 72 : uv[i + 1]) * tau + 0.006 * noise
        const fuzz = noise * (0.003 + 0.084 * pow(seeds[i + 2], 8))
        let a, b, c, tilt, turn
        if (index === 0) {
          const angle = v + u + 0.56 * sin(u * 2)
          const r = 0.655 + (0.337 + fuzz + 0.045 * sin(u * 3)) * cos(angle) + 0.028 * sin(3 * u + 0.8)
          a = r * cos(u) * 1.06
          b = r * sin(u)
          c = (0.254 + fuzz) * sin(angle) + 0.335 * sin(2 * u - 1.27) + 0.045 * cos(3 * u)
          tilt = 0.92
          turn = 0.72
        } else if (index === 1) {
          const r = 0.554 + 0.25 * cos(3 * u),
            width = 0.18 + fuzz
          a = (r + width * cos(v + u * 4)) * cos(2 * u)
          b = (r + width * cos(v + u * 4)) * sin(2 * u)
          c = 0.37 * sin(3 * u) + width * sin(v + u * 4)
          tilt = 0.31
          turn = -0.23
        } else {
          const winding = u * 1.48 + Math.PI * (i % 2)
          const r = 0.33 + (0.115 + fuzz) * cos(v)
          a = r * cos(winding)
          b = (u / Math.PI - 1) * 1.02 + 0.07 * sin(v)
          c = r * sin(winding)
          if (i % 7 === 0) {
            const band = (Math.floor(u * 6) / 6) * 1.48
            a = 0.33 * cos(band) * noise * 2
            b = (band / 1.48 / Math.PI - 1) * 1.02 + 0.025 * cos(v)
            c = 0.33 * sin(band) * noise * 2
          }
          tilt = 0.12
          turn = -0.72
        }
        const by = b * cos(tilt) - c * sin(tilt)
        pts[i] = a * cos(turn) - by * sin(turn)
        pts[i + 1] = a * sin(turn) + by * cos(turn)
        pts[i + 2] = b * sin(tilt) + c * cos(tilt)
      }
      return pts
    }
    function buffer(name) {
      const loc = gl.getAttribLocation(program, name)
      const buf = gl.createBuffer()
      gl.enableVertexAttribArray(loc)
      gl.bindBuffer(gl.ARRAY_BUFFER, buf)
      gl.vertexAttribPointer(loc, 3, gl.FLOAT, false, 0, 0)
      return (data) => {
        gl.bindBuffer(gl.ARRAY_BUFFER, buf)
        gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW)
      }
    }
    buffer('seed')(seeds)
    const from = buffer('from'),
      to = buffer('to')
    let points = surface(current)
    from(points)
    to(points)
    update = (index) => {
      from(points)
      points = surface(index)
      to(points)
    }
    const loc = (name) => gl.getUniformLocation(program, name)
    const t = loc('t'),
      tilt = loc('tilt'),
      size = loc('size'),
      phase = loc('phase')
    draw = () => {
      gl.clear(gl.COLOR_BUFFER_BIT)
      gl.uniform1f(t, time)
      gl.uniform1f(phase, transition)
      gl.uniform2f(tilt, x, y)
      // Keep the light per pixel similar with fewer points on small screens.
      const ratio = compact.matches ? 0.56 : 1
      gl.uniform1f(size, canvas.width / (870 * Math.sqrt(ratio)))
      gl.drawArrays(gl.POINTS, 0, Math.round(count * ratio))
    }
  }
  function render(now) {
    frame = 0
    if (!active || !draw || dialog.open) return
    // Limit idle motion on handheld and high refresh rate displays.
    if (last && !paused && now - last < (compact.matches ? 30 : 15)) {
      frame = requestAnimationFrame(render)
      return
    }
    if (!paused && last) time += Math.min(now - last, 50) * 0.00055
    last = now
    if (transition < 1) transition = Math.min(1, Math.max(0, (now - start) / 1050))
    if (transition === 1 && current !== target) morph()
    x += (dx - x) * 0.055
    y += (dy - y) * 0.055
    draw()
    canvas.classList.add('on')
    if (!paused || transition < 1) frame = requestAnimationFrame(render)
  }
  function refresh() {
    if (active && !frame && draw) {
      last = 0
      frame = requestAnimationFrame(render)
    }
  }
  function morph() {
    current = target
    update(current)
    start = performance.now()
    transition = paused ? 1 : 0
  }
  function select(step) {
    target = (target + step + 3) % 3
    document.querySelector('#number').textContent = '0' + (target + 1)
    document.querySelector('.ruler').style.setProperty('--index', target)
    poster.src = 'images/form-' + target + '.webp'
    if (!draw || transition < 1) return
    morph()
    refresh()
  }
  back.onclick = () => select(-1)
  next.onclick = () => select(1)
  function setPaused(value) {
    paused = value
    if (paused) transition = 1
    motion.setAttribute('aria-pressed', String(paused))
    refresh()
  }
  motion.onclick = () => setPaused(!paused)
  reduce.onchange = () => setPaused(reduce.matches)
  if (gl) setup()
  if (!draw) {
    motion.hidden = true
    return
  }
  setPaused(paused)
  dialog.addEventListener('close', refresh)
  canvas.addEventListener('webglcontextlost', () => {
    canvas.classList.remove('on')
    draw = null
    motion.hidden = true
  })
  new ResizeObserver(() => {
    canvas.width = canvas.height = Math.min(
      1800,
      Math.round(canvas.clientWidth * Math.max(1.45, devicePixelRatio)),
    )
    gl.viewport(0, 0, canvas.width, canvas.height)
    refresh()
  }).observe(canvas)
  new IntersectionObserver(([entry]) => {
    active = entry.isIntersecting
    refresh()
  }).observe(stage)
  stage.addEventListener('pointermove', (e) => {
    if (e.pointerType !== 'mouse' || paused) return
    const rect = stage.getBoundingClientRect()
    dx = ((e.clientX - rect.left) / rect.width - 0.5) * 0.68
    dy = ((e.clientY - rect.top) / rect.height - 0.5) * 0.68
  })
  stage.addEventListener('pointerleave', () => {
    dx = dy = 0
  })
})()
