/**
 * color_manager.js - Manages subsystem group colors, per-volume overrides, and presets.
 */
class ColorManager {
  constructor(presets) {
    this.presets = presets || {};
    this.theme = {
      preset: "atlas_classic",
      groups: {},
      volumes: {},
      opacities: {},
    };
    this.hiddenVolumes = new Set();
  }

  setPreset(presetName) {
    this.theme.preset = presetName;
    this.theme.groups = {};
    this.theme.volumes = {};
  }

  setGroupColor(groupName, hexColor) {
    this.theme.groups[groupName] = hexColor;
  }

  setVolumeColor(volumeName, hexColor) {
    this.theme.volumes[volumeName] = hexColor;
  }

  getColor(volumeName, groupName) {
    if (this.theme.volumes[volumeName]) return this.theme.volumes[volumeName];
    if (this.theme.groups[groupName]) return this.theme.groups[groupName];
    const preset = this.presets[this.theme.preset] || this.presets.atlas_classic || {};
    return preset[groupName] || "#607d8b";
  }

  setVisible(volumeName, visible) {
    if (visible) this.hiddenVolumes.delete(volumeName);
    else this.hiddenVolumes.add(volumeName);
  }

  isVisible(volumeName) {
    return !this.hiddenVolumes.has(volumeName);
  }
}
