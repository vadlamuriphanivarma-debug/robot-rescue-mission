<template>
  <div tabindex="0"
       ref="pilot"
       @click="focusPilot"
       @keydown="onLocalKey"
       :style="stripStyle">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;">
      <div style="display:flex;align-items:center;gap:6px;">
        <span :style="dotStyle"></span>
        <b style="color:#00e5ff;letter-spacing:1.1px;font-size:10px;">KEYBOARD READY</b>
        <span style="color:#9db4d4;font-size:11px;">Arrows / WASD move &middot; Space pause &middot; R reset</span>
      </div>
      <div style="display:flex;align-items:center;gap:4px;">
        <span :style="keyBadgeStyle('up')">&uarr;</span>
        <span :style="keyBadgeStyle('left')">&larr;</span>
        <span :style="keyBadgeStyle('down')">&darr;</span>
        <span :style="keyBadgeStyle('right')">&rarr;</span>
      </div>
    </div>
  </div>
</template>

<script>
module.exports = {
  data() {
    return {
      activeKey: '',
      focused: false,
      _resetTimer: null,
      _lastTs: 0,
      _lastKey: '',
    };
  },
  computed: {
    stripStyle() {
      const border = this.activeKey ? '#00e5ff' : (this.focused ? '#22d3ee' : '#1b3b60');
      const glow = this.activeKey ? '0 0 12px rgba(0,229,255,0.32)' : 'none';
      return (
        'outline:none;cursor:pointer;padding:6px 10px;' +
        'border:1px solid ' + border + ';border-radius:7px;' +
        'background:#060e1c;color:#9db4d4;' +
        'box-shadow:' + glow + ';transition:border-color 0.12s, box-shadow 0.12s;' +
        'user-select:none;'
      );
    },
    dotStyle() {
      return (
        'display:inline-block;width:7px;height:7px;border-radius:50%;' +
        'background:' + (this.activeKey ? '#00e5ff' : '#22e07a') + ';' +
        'box-shadow:0 0 6px ' + (this.activeKey ? '#00e5ff' : '#22e07a') + ';'
      );
    },
  },
  mounted() {
    this._keyHandler = (e) => {
      if (this._isEditable(e.target)) return;
      const mapped = this._mapKey(e);
      if (!mapped) return;
      // Stop page scroll and prevent focused buttons from re-firing on Space.
      e.preventDefault();
      if (document.activeElement && document.activeElement.tagName === 'BUTTON') {
        document.activeElement.blur();
      }
      this._emitKey(mapped.key, mapped.code, mapped.badge);
    };
    window.addEventListener('keydown', this._keyHandler, true);
    document.addEventListener('keydown', this._keyHandler, true);
    if (this.$refs.pilot) {
      this.$refs.pilot.addEventListener('focus', () => { this.focused = true; });
      this.$refs.pilot.addEventListener('blur', () => { this.focused = false; });
    }
  },
  beforeDestroy() {
    this._cleanup();
  },
  destroyed() {
    this._cleanup();
  },
  beforeUnmount() {
    this._cleanup();
  },
  methods: {
    _cleanup() {
      if (this._keyHandler) {
        window.removeEventListener('keydown', this._keyHandler, true);
        document.removeEventListener('keydown', this._keyHandler, true);
      }
      if (this._resetTimer) {
        clearTimeout(this._resetTimer);
        this._resetTimer = null;
      }
    },
    _isEditable(target) {
      if (!target) return false;
      const tag = (target.tagName || '').toUpperCase();
      return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || target.isContentEditable;
    },
    _mapKey(e) {
      const k = e.key || '';
      const c = e.code || '';
      if (k === 'ArrowUp' || k === 'Up' || c === 'ArrowUp' || k === 'w' || k === 'W' || c === 'KeyW') {
        return { key: 'ArrowUp', code: 'ArrowUp', badge: 'up' };
      }
      if (k === 'ArrowDown' || k === 'Down' || c === 'ArrowDown' || k === 's' || k === 'S' || c === 'KeyS') {
        return { key: 'ArrowDown', code: 'ArrowDown', badge: 'down' };
      }
      if (k === 'ArrowLeft' || k === 'Left' || c === 'ArrowLeft' || k === 'a' || k === 'A' || c === 'KeyA') {
        return { key: 'ArrowLeft', code: 'ArrowLeft', badge: 'left' };
      }
      if (k === 'ArrowRight' || k === 'Right' || c === 'ArrowRight' || k === 'd' || k === 'D' || c === 'KeyD') {
        return { key: 'ArrowRight', code: 'ArrowRight', badge: 'right' };
      }
      if (k === ' ' || k === 'Spacebar' || k === 'Space' || c === 'Space') {
        return { key: ' ', code: 'Space', badge: 'space' };
      }
      if (k === 'r' || k === 'R' || c === 'KeyR') {
        return { key: 'r', code: 'KeyR', badge: 'reset' };
      }
      return null;
    },
    _emitKey(key, code, badge) {
      // Deduplicate because both capture listeners may see the same event.
      const now = Date.now();
      if (key === this._lastKey && now - this._lastTs < 25) return;
      this._lastKey = key;
      this._lastTs = now;

      this.activeKey = badge;
      if (this._resetTimer) clearTimeout(this._resetTimer);
      this._resetTimer = setTimeout(() => { this.activeKey = ''; }, 180);

      const payload = { key: key, code: code };
      if (typeof this.key_down === 'function') {
        this.key_down(payload);
      } else if (typeof this.event_key_down === 'function') {
        this.event_key_down(payload);
      }
    },
    onLocalKey(e) {
      if (this._isEditable(e.target)) return;
      const mapped = this._mapKey(e);
      if (!mapped) return;
      e.preventDefault();
      this._emitKey(mapped.key, mapped.code, mapped.badge);
    },
    focusPilot() {
      if (this.$refs.pilot) {
        this.$refs.pilot.focus();
      }
    },
    keyBadgeStyle(name) {
      const active = this.activeKey === name;
      return (
        'display:inline-flex;align-items:center;justify-content:center;' +
        'width:20px;height:18px;border-radius:4px;font-size:11px;font-weight:800;' +
        'background:' + (active ? '#00e5ff' : '#0f1f38') + ';' +
        'color:' + (active ? '#04101f' : '#9dc0eb') + ';' +
        'border:1px solid ' + (active ? '#00e5ff' : '#24466f') + ';' +
        'transition:all 0.08s ease;'
      );
    },
  },
};
</script>
