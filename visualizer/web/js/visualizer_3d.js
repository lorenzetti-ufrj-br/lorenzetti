/**
 * visualizer_3d.js - Interactive 3D WebGL Detector Visualizer (Three.js)
 * with arrow-key lateral/vertical panning and exact camera state export for 3D vector PDF.
 */
class Visualizer3D {
  constructor(containerId, colorManager) {
    this.container = document.getElementById(containerId);
    this.colorManager = colorManager;
    this.volumeMeshes = new Map();
    this.interactiveMeshes = [];
    this.wedgeAngle = 270;
    this.axialCut = false;
    this.globalOpacity = 0.55;
    this.showCells = false;
    this.geometryData = null;
    this.eventData = null;
    this.minEnergyMeV = 50;
    this.gridGroup = new THREE.Group();
    this.eventGroup = new THREE.Group();

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x0b1120);

    const w = this.container.clientWidth || 800;
    const h = this.container.clientHeight || 600;
    this.camera = new THREE.PerspectiveCamera(45, w / h, 10, 100000);
    this.camera.position.set(8500, 5200, 9500);

    this.renderer = new THREE.WebGLRenderer({ antialias: true });
    this.renderer.setSize(w, h);
    this.renderer.setPixelRatio(window.devicePixelRatio || 1);
    this.container.appendChild(this.renderer.domElement);

    this.controls = new THREE.OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.target.set(0, 0, 0);

    this.scene.add(new THREE.AmbientLight(0xffffff, 0.65));
    const dir = new THREE.DirectionalLight(0xffffff, 0.85);
    dir.position.set(10000, 14000, 12000);
    this.scene.add(dir);

    this.axesHelper = new THREE.AxesHelper(5500);
    this.scene.add(this.axesHelper);
    this.scene.add(this.gridGroup);
    this.scene.add(this.eventGroup);

    window.addEventListener("resize", () => this.resize());
    this._animate();
  }

  resize() {
    const w = this.container.clientWidth;
    const h = this.container.clientHeight;
    if (w > 0 && h > 0) {
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(w, h);
    }
  }

  _animate() {
    requestAnimationFrame(() => this._animate());
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }

  loadGeometry(geometryData) {
    this.geometryData = geometryData;
    this.rebuildMeshes();
  }

  rebuildMeshes() {
    for (const mesh of this.interactiveMeshes) {
      this.scene.remove(mesh);
      mesh.geometry.dispose();
      mesh.material.dispose();
    }
    this.volumeMeshes.clear();
    this.interactiveMeshes = [];
    if (!this.geometryData) return;

    const phiLen = THREE.MathUtils.degToRad(this.wedgeAngle);
    for (const vol of this.geometryData.volumes) {
      const b = vol.bounds;
      let z0 = b.zmin;
      let z1 = b.zmax;
      if (this.axialCut) {
        if (z1 <= 0) continue;
        z0 = Math.max(0, z0);
      }
      const lenZ = z1 - z0;
      const r0 = b.rmin;
      const r1 = b.rmax;
      if (lenZ <= 0 || r1 <= r0) continue;

      const shape = new THREE.Shape();
      shape.absarc(0, 0, r1, 0, phiLen, false);
      if (this.wedgeAngle < 360) {
        shape.lineTo(r0 * Math.cos(phiLen), r0 * Math.sin(phiLen));
        shape.absarc(0, 0, r0, phiLen, 0, true);
        shape.closePath();
      } else {
        const hole = new THREE.Path();
        hole.absarc(0, 0, r0, 0, Math.PI * 2, true);
        shape.holes.push(hole);
      }

      const geo = new THREE.ExtrudeGeometry(shape, { depth: lenZ, bevelEnabled: false, curveSegments: 32 });
      geo.translate(0, 0, z0);

      const colorHex = this.colorManager.getColor(vol.name, vol.group);
      const mat = new THREE.MeshPhongMaterial({
        color: new THREE.Color(colorHex),
        transparent: true,
        opacity: this.globalOpacity,
        depthWrite: this.globalOpacity >= 0.99,
        side: THREE.DoubleSide,
      });

      const mesh = new THREE.Mesh(geo, mat);
      mesh.userData = { volume: vol };
      mesh.visible = this.colorManager.isVisible(vol.name);
      this.scene.add(mesh);
      this.volumeMeshes.set(vol.name, mesh);
      this.interactiveMeshes.push(mesh);
    }
    this.rebuildCellGrid();
    this.rebuildEventCells();
  }

  _clearGroup(grp) {
    while (grp.children.length > 0) {
      const ch = grp.children[0];
      grp.remove(ch);
      if (ch.geometry) ch.geometry.dispose();
      if (ch.material) ch.material.dispose();
    }
  }

  setShowCells(flag) {
    this.showCells = !!flag;
    this.rebuildCellGrid();
  }

  rebuildCellGrid() {
    this._clearGroup(this.gridGroup);
    if (!this.showCells || !this.geometryData) return;

    const phiLen = THREE.MathUtils.degToRad(this.wedgeAngle);
    const positions = [];

    for (const vol of this.geometryData.volumes) {
      if (!vol.readout || !this.colorManager.isVisible(vol.name)) continue;
      const b = vol.bounds;
      let z0 = b.zmin;
      let z1 = b.zmax;
      if (this.axialCut) {
        if (z1 <= 0) continue;
        z0 = Math.max(0, z0);
      }
      const r = b.rmax;
      if (r <= 0 || z1 <= z0) continue;

      // Phi lines + Eta rings (both Barrel/Horizontal and Forward/Vertical endcaps)
      const dPhi = vol.readout.delta_phi || 0.1;
      const nPhi = Math.min(64, Math.max(6, Math.round(phiLen / dPhi)));
      const dEta = vol.readout.delta_eta || 0.1;
      const ringSegs = 32;

      if (vol.plates === "Vertical") {
        // Draw radial phi spokes on front/back faces and concentric eta rings
        const zFace = z0 >= 0 ? z0 : z1;
        for (let k = 0; k <= nPhi; k++) {
          const phi = (k * phiLen) / nPhi;
          const c = Math.cos(phi), s = Math.sin(phi);
          positions.push(b.rmin * c, b.rmin * s, zFace, r * c, r * s, zFace);
        }
        const absZ = Math.abs(zFace);
        const etaLo = Math.asinh(absZ / r);
        const etaHi = Math.asinh(absZ / Math.max(1, b.rmin));
        const step = Math.max(dEta, (etaHi - etaLo) / 10);
        for (let eta = Math.ceil(etaLo / step) * step; eta <= etaHi; eta += step) {
          const rRing = absZ / Math.sinh(eta);
          if (rRing < b.rmin || rRing > r) continue;
          for (let s = 0; s < ringSegs; s++) {
            const p0 = (s * phiLen) / ringSegs;
            const p1 = ((s + 1) * phiLen) / ringSegs;
            positions.push(
              rRing * Math.cos(p0), rRing * Math.sin(p0), zFace,
              rRing * Math.cos(p1), rRing * Math.sin(p1), zFace
            );
          }
        }
      } else {
        for (let k = 0; k <= nPhi; k++) {
          const phi = (k * phiLen) / nPhi;
          const x = r * Math.cos(phi);
          const y = r * Math.sin(phi);
          positions.push(x, y, z0, x, y, z1);
        }
        const etaMin = Math.asinh(z0 / r);
        const etaMax = Math.asinh(z1 / r);
        const step = Math.max(dEta, (etaMax - etaMin) / 24);
        for (let eta = Math.ceil(etaMin / step) * step; eta <= etaMax; eta += step) {
          const z = r * Math.sinh(eta);
          if (z < z0 || z > z1) continue;
          for (let s = 0; s < ringSegs; s++) {
            const p0 = (s * phiLen) / ringSegs;
            const p1 = ((s + 1) * phiLen) / ringSegs;
            positions.push(
              r * Math.cos(p0), r * Math.sin(p0), z,
              r * Math.cos(p1), r * Math.sin(p1), z
            );
          }
        }
      }
    }

    if (positions.length > 0) {
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
      const mat = new THREE.LineBasicMaterial({ color: 0xe2e8f0, transparent: true, opacity: 0.35 });
      this.gridGroup.add(new THREE.LineSegments(geo, mat));
    }
  }

  setEventData(eventData, minEnergyMeV = 50) {
    this.eventData = eventData;
    this.minEnergyMeV = minEnergyMeV;
    if (eventData && eventData.cells && eventData.cells.length > 0 && this.globalOpacity > 0.4) {
      this.globalOpacity = 0.25;
      const sl = document.getElementById("slider-opacity");
      const vl = document.getElementById("val-opacity");
      if (sl) sl.value = "25";
      if (vl) vl.textContent = "25%";
      this.refreshStyles();
    }
    this.rebuildEventCells();
  }

  rebuildEventCells() {
    this._clearGroup(this.eventGroup);
    if (!this.eventData || !this.eventData.cells || !this.geometryData) return;

    const sampVols = new Map();
    for (const vol of this.geometryData.volumes) {
      if (vol.readout && vol.readout.sampling !== undefined) {
        const sid = Number(vol.readout.sampling);
        if (!sampVols.has(sid)) sampVols.set(sid, []);
        sampVols.get(sid).push(vol);
      }
    }
    const pickVol = (sid, eta) => {
      const list = sampVols.get(sid);
      if (!list || !list.length) return null;
      if (list.length === 1) return list[0];
      return list.find((v) => (eta >= 0 ? v.bounds.zmax > 0 : v.bounds.zmin < 0)) || list[0];
    };

    const eMin = Math.max(1, this.minEnergyMeV || 50);
    const eMax = Math.max(eMin * 2, this.eventData.max_e || eMin * 2);

    for (const c of this.eventData.cells) {
      const vol = pickVol(Number(c.sampling), c.eta);
      if (!vol) continue;
      const sb = vol.bounds;
      const isVertical = vol.plates === "Vertical" && Math.abs(c.eta) > 0.2;

      let rMid, dr, z, dz;
      if (isVertical) {
        z = 0.5 * (sb.zmin + sb.zmax);
        dz = Math.max(30, sb.zmax - sb.zmin);
        rMid = Math.min(sb.rmax, Math.max(sb.rmin, Math.abs(z) / Math.sinh(Math.abs(c.eta))));
        dr = Math.max(30, Math.abs(Math.abs(z) / Math.sinh(Math.max(0.1, Math.abs(c.eta) - 0.5 * c.deta)) - Math.abs(z) / Math.sinh(Math.max(0.1, Math.abs(c.eta) + 0.5 * c.deta))));
      } else {
        rMid = 0.5 * (sb.rmin + sb.rmax);
        dr = Math.max(30, sb.rmax - sb.rmin);
        z = rMid * Math.sinh(c.eta);
        dz = Math.max(30, Math.abs(rMid * (Math.sinh(c.eta + 0.5 * c.deta) - Math.sinh(c.eta - 0.5 * c.deta))));
      }
      const dphiArc = Math.max(30, rMid * c.dphi);

      if (this.axialCut && z < 0) continue;

      const norm = (Math.log10(Math.max(c.e, eMin)) - Math.log10(eMin)) / Math.max(1e-6, Math.log10(eMax) - Math.log10(eMin));
      const t = Math.max(0.05, Math.min(1, norm));
      const col = new THREE.Color(
        Math.min(1, t * 1.8),
        Math.max(0, Math.min(1, (t - 0.35) * 1.6)),
        Math.max(0, (0.5 - t) * 1.2)
      );

      const box = new THREE.Mesh(
        new THREE.BoxGeometry(dr, dphiArc, dz),
        new THREE.MeshBasicMaterial({ color: col })
      );
      box.position.set(rMid * Math.cos(c.phi), rMid * Math.sin(c.phi), z);
      box.rotation.z = c.phi;
      box.renderOrder = 10;
      this.eventGroup.add(box);
    }
  }

  refreshStyles() {
    for (const [name, mesh] of this.volumeMeshes.entries()) {
      const vol = mesh.userData.volume;
      mesh.visible = this.colorManager.isVisible(name);
      mesh.material.color.set(this.colorManager.getColor(name, vol.group));
      mesh.material.opacity = this.globalOpacity;
      mesh.material.depthWrite = this.globalOpacity >= 0.99;
      mesh.material.needsUpdate = true;
    }
    this.rebuildCellGrid();
  }

  panByArrows(dx, dy) {
    const forward = new THREE.Vector3();
    this.camera.getWorldDirection(forward);
    const right = new THREE.Vector3().crossVectors(forward, this.camera.up).normalize();
    const up = new THREE.Vector3().crossVectors(right, forward).normalize();
    const step = this.camera.position.distanceTo(this.controls.target) * 0.05;
    const offset = new THREE.Vector3()
      .addScaledVector(right, dx * step)
      .addScaledVector(up, dy * step);
    this.camera.position.add(offset);
    this.controls.target.add(offset);
    this.controls.update();
  }

  orbitByArrows(dAz, dEl) {
    const offset = this.camera.position.clone().sub(this.controls.target);
    const sph = new THREE.Spherical().setFromVector3(offset);
    sph.theta += dAz * 0.08;
    sph.phi = Math.max(0.1, Math.min(Math.PI - 0.1, sph.phi + dEl * 0.08));
    offset.setFromSpherical(sph);
    this.camera.position.copy(this.controls.target).add(offset);
    this.controls.update();
  }

  zoomByFactor(factor) {
    const offset = this.camera.position.clone().sub(this.controls.target).multiplyScalar(factor);
    this.camera.position.copy(this.controls.target).add(offset);
    this.controls.update();
  }

  setCameraPreset(preset) {
    this.controls.target.set(0, 0, 0);
    this.camera.up.set(0, 1, 0);
    if (preset === "xy") this.camera.position.set(0, 0, 14000);
    else if (preset === "rz" || preset === "horiz") {
      // Align beam axis (Z) perfectly horizontal on screen with zero roll
      const dist = Math.max(8000, this.camera.position.length());
      this.camera.position.set(dist, 0, 0);
    } else if (preset === "top") this.camera.position.set(0, 14000, 1);
    else this.camera.position.set(8500, 5200, 9500);
    this.camera.lookAt(0, 0, 0);
    this.controls.update();
  }

  getCameraState() {
    const p = this.camera.position;
    const t = this.controls.target;
    const u = this.camera.up;
    return {
      position: [p.x, p.y, p.z],
      target: [t.x, t.y, t.z],
      up: [u.x, u.y, u.z],
      fov: this.camera.fov,
      wedge_angle: this.wedgeAngle,
      axial_cut: this.axialCut,
      global_opacity: this.globalOpacity,
    };
  }
}
