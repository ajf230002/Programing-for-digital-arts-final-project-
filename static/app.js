window.addEventListener('DOMContentLoaded', () => {
  const canvas = document.getElementById('glcanvas');
  const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
  if (!gl) {
    alert('WebGL is disabled in this browser.');
    return;
  }

  const vsSource = `
    attribute vec3 aPos;
    attribute vec3 aNorm;
    attribute vec2 aUV;
    uniform mat4 uMVP;
    uniform mat3 uNormalMat;
    uniform float uRepeat;
    varying vec2 vUV;
    varying vec3 vNorm;
    void main() {
      vUV = aUV * uRepeat;
      vNorm = normalize(uNormalMat * aNorm);
      gl_Position = uMVP * vec4(aPos, 1.0);
    }`;

  const fsSource = `
    precision highp float;
    varying vec2 vUV;
    varying vec3 vNorm;
    uniform sampler2D uAlbedo;
    uniform sampler2D uNormal;
    uniform sampler2D uRoughness;
    uniform sampler2D uAO;
    uniform vec3 uLightDir;
    void main() {
      vec3 albedo = texture2D(uAlbedo, vUV).rgb;
      vec3 mapN = texture2D(uNormal, vUV).rgb * 2.0 - 1.0;
      float rough = texture2D(uRoughness, vUV).r;
      float ao = texture2D(uAO, vUV).r;

      vec3 N = normalize(vNorm + vec3(mapN.x, mapN.y, 0.0) * 0.85);
      vec3 L = normalize(uLightDir);
      vec3 V = vec3(0.0, 0.0, 1.0);
      vec3 H = normalize(L + V);

      float diff = max(dot(N, L), 0.0);
      float shininess = mix(64.0, 4.0, rough);
      float spec = pow(max(dot(N, H), 0.0), shininess) * (1.0 - rough * 0.8);

      vec3 color = albedo * ao * (0.25 + diff * 0.95) + vec3(spec * 0.45);
      gl_FragColor = vec4(color, 1.0);
    }`;

  function compile(type, src) {
    const s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
      console.error(gl.getShaderInfoLog(s));
    }
    return s;
  }

  const prog = gl.createProgram();
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, vsSource));
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fsSource));
  gl.linkProgram(prog);
  gl.useProgram(prog);

  function createSphere(stacks = 48, slices = 48) {
    const pos = [], norm = [], uv = [], idx = [];
    for (let i = 0; i <= stacks; i++) {
      const v = i / stacks, phi = v * Math.PI;
      for (let j = 0; j <= slices; j++) {
        const u = j / slices, theta = u * Math.PI * 2;
        const x = Math.cos(theta) * Math.sin(phi);
        const y = Math.cos(phi);
        const z = Math.sin(theta) * Math.sin(phi);
        pos.push(x * 0.72, y * 0.72, z * 0.72);
        norm.push(x, y, z);
        uv.push(u, v);
      }
    }
    for (let i = 0; i < stacks; i++) {
      for (let j = 0; j < slices; j++) {
        const a = i * (slices + 1) + j, b = a + slices + 1;
        idx.push(a, b, a + 1, b, b + 1, a + 1);
      }
    }
    return { pos: new Float32Array(pos), norm: new Float32Array(norm), uv: new Float32Array(uv), idx: new Uint16Array(idx) };
  }

  function createPlane() {
    return {
      pos: new Float32Array([-0.75, -0.75, 0, 0.75, -0.75, 0, 0.75, 0.75, 0, -0.75, 0.75, 0]),
      norm: new Float32Array([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1]),
      uv: new Float32Array([0, 1, 1, 1, 1, 0, 0, 0]),
      idx: new Uint16Array([0, 1, 2, 0, 2, 3])
    };
  }

  const meshes = { sphere: createSphere(), plane: createPlane() };
  let currentMesh = meshes.sphere;
  const buffers = [gl.createBuffer(), gl.createBuffer(), gl.createBuffer(), gl.createBuffer()];
  const attribs = ['aPos', 'aNorm', 'aUV'].map(name => gl.getAttribLocation(prog, name));

  function uploadMesh(m) {
    [m.pos, m.norm, m.uv].forEach((arr, i) => {
      gl.bindBuffer(gl.ARRAY_BUFFER, buffers[i]);
      gl.bufferData(gl.ARRAY_BUFFER, arr, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(attribs[i]);
      gl.vertexAttribPointer(attribs[i], i === 2 ? 2 : 3, gl.FLOAT, false, 0, 0);
    });
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, buffers[3]);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, m.idx, gl.STATIC_DRAW);
    currentMesh = m;
  }
  uploadMesh(meshes.sphere);

  const textures = {};
  ['albedo', 'normal', 'roughness', 'ao'].forEach((name, unit) => {
    const tex = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([128, 128, 255, 255]));
    gl.uniform1i(gl.getUniformLocation(prog, 'u' + name.charAt(0).toUpperCase() + name.slice(1)), unit);
    textures[name] = { tex, unit };
  });

  function setTexture(name, dataUrl) {
    const img = new Image();
    img.onload = () => {
      const { tex, unit } = textures[name];
      gl.activeTexture(gl.TEXTURE0 + unit);
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    };
    img.src = dataUrl;
  }

  let rotX = 0.2, rotY = 0.4, dragging = false, lastX = 0, lastY = 0, lightDeg = 45;
  canvas.addEventListener('mousedown', e => { dragging = true; lastX = e.clientX; lastY = e.clientY; });
  window.addEventListener('mouseup', () => dragging = false);
  window.addEventListener('mousemove', e => {
    if (!dragging) return;
    rotY += (e.clientX - lastX) * 0.01;
    rotX += (e.clientY - lastY) * 0.01;
    lastX = e.clientX; lastY = e.clientY;
  });

  function render() {
    canvas.width = canvas.clientWidth || 600;
    canvas.height = canvas.clientHeight || 400;
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clearColor(0.07, 0.08, 0.1, 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);

    const aspect = canvas.width / canvas.height;
    const cx = Math.cos(rotX), sx = Math.sin(rotX), cy = Math.cos(rotY), sy = Math.sin(rotY);
    const sxScale = 1 / aspect;
    const mvp = new Float32Array([
      cy * sxScale, sx * sy, -cx * sy, 0,
      0, cx, sx, 0,
      sy * sxScale, -sx * cy, cx * cy, 0,
      0, 0, 0, 1
    ]);
    const nMat = new Float32Array([cy, sx * sy, -cx * sy, 0, cx, sx, sy, -sx * cy, cx * cy]);

    gl.uniformMatrix4fv(gl.getUniformLocation(prog, 'uMVP'), false, mvp);
    gl.uniformMatrix3fv(gl.getUniformLocation(prog, 'uNormalMat'), false, nMat);
    gl.uniform1f(gl.getUniformLocation(prog, 'uRepeat'), document.getElementById('meshSelect').value === 'plane' ? 2.0 : 1.0);

    const rad = lightDeg * Math.PI / 180;
    gl.uniform3f(gl.getUniformLocation(prog, 'uLightDir'), Math.cos(rad), 0.6, Math.sin(rad));

    gl.drawElements(gl.TRIANGLES, currentMesh.idx.length, gl.UNSIGNED_SHORT, 0);
    requestAnimationFrame(render);
  }

  function getSliderPayload() {
    return {
      seamless: document.getElementById('seamless').value,
      contrast: document.getElementById('contrast').value,
      blur: document.getElementById('blur').value,
      normal_strength: document.getElementById('normal_strength').value,
      ao_strength: document.getElementById('ao_strength').value
    };
  }

  let timer;
  async function updateMaps() {
    const res = await fetch('/process', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(getSliderPayload())
    });
    if (!res.ok) {
      const err = await res.json();
      console.error('Process error:', err);
      return;
    }
    const data = await res.json();
    ['albedo', 'height', 'normal', 'roughness', 'ao', 'orm'].forEach(k => {
      document.getElementById(`img-${k}`).src = data[k];
    });
    ['albedo', 'normal', 'roughness', 'ao'].forEach(k => setTexture(k, data[k]));
  }

  ['seamless', 'contrast', 'blur', 'normal_strength', 'ao_strength'].forEach(id => {
    const el = document.getElementById(id);
    const map = { seamless: 'val-seamless', contrast: 'val-contrast', blur: 'val-blur', normal_strength: 'val-normal', ao_strength: 'val-ao' };
    el.addEventListener('input', () => {
      document.getElementById(map[id]).textContent = el.value;
      clearTimeout(timer);
      timer = setTimeout(updateMaps, 100);
    });
  });

  document.getElementById('lightAngle').addEventListener('input', e => {
    lightDeg = e.target.value;
    document.getElementById('val-light').textContent = `${lightDeg}°`;
  });

  document.getElementById('meshSelect').addEventListener('change', e => uploadMesh(meshes[e.target.value]));

  document.getElementById('fileInput').addEventListener('change', async e => {
    if (!e.target.files.length) return;
    const fd = new FormData();
    fd.append('image', e.target.files[0]);
    await fetch('/upload', { method: 'POST', body: fd });
    updateMaps();
  });

  document.getElementById('exportBtn').addEventListener('click', async () => {
    const btn = document.getElementById('exportBtn');
    btn.textContent = 'Packaging UE5 ZIP...';
    btn.disabled = true;

    const res = await fetch('/export', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(getSliderPayload())
    });

    if (res.ok) {
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'UE5_PBR_Textures.zip';
      a.click();
      URL.revokeObjectURL(url);
    }

    btn.textContent = 'Export Unreal Engine PBR (.zip)';
    btn.disabled = false;
  });

  updateMaps();
  render();
});
