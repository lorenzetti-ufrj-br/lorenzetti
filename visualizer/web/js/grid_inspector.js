/**
 * grid_inspector.js - Click-to-inspect volume details in the 3D WebGL view.
 */
class GridInspector {
  constructor(visualizer3d) {
    this.visualizer = visualizer3d;
    this.raycaster = new THREE.Raycaster();
    this.mouse = new THREE.Vector2();
    this.card = document.getElementById("inspector-card");
    this.titleEl = document.getElementById("insp-name");
    this.bodyEl = document.getElementById("insp-body");

    document.getElementById("insp-close").addEventListener("click", () => {
      this.card.classList.add("hidden");
    });

    this.visualizer.renderer.domElement.addEventListener("click", (e) => this._onClick(e));
  }

  _onClick(e) {
    const rect = this.visualizer.renderer.domElement.getBoundingClientRect();
    this.mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    this.mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    this.raycaster.setFromCamera(this.mouse, this.visualizer.camera);
    const hits = this.raycaster.intersectObjects(this.visualizer.interactiveMeshes.filter((m) => m.visible));
    if (!hits.length) return;
    const vol = hits[0].object.userData.volume;
    const b = vol.bounds;
    this.titleEl.textContent = vol.name;
    let html = `
      <div><strong>Grupo:</strong> ${vol.group}</div>
      <div><strong>R:</strong> ${b.rmin.toFixed(1)} – ${b.rmax.toFixed(1)} mm</div>
      <div><strong>Z:</strong> ${b.zmin.toFixed(1)} – ${b.zmax.toFixed(1)} mm</div>
      <div><strong>Absorber:</strong> ${(vol.materials && vol.materials.absorber) || "-"}</div>
    `;
    if (vol.magnetic_field) {
      html += `<div><strong>Campo:</strong> ${vol.magnetic_field.type} (${vol.magnetic_field.bz} T)</div>`;
    }
    this.bodyEl.innerHTML = html;
    this.card.classList.remove("hidden");
  }
}
