/**
 * Ecliptic - Photo Gallery with Spring Physics
 * Based on chenglou's gallery.html spring physics system
 * Adapted for API-driven photo gallery with semantic search
 */

'use strict';

// ===================================
// Audio Engine (Web Audio API)
// ===================================

class AudioEngine {
  constructor() {
    this.ctx = null;
    this.enabled = true;
    this.volume = 0.3;
  }

  init() {
    if (this.ctx) return;
    try {
      this.ctx = new (window.AudioContext || window.webkitAudioContext)();
    } catch (e) {
      console.warn('Web Audio API not supported');
      this.enabled = false;
    }
  }

  click() {
    if (!this.enabled) return;
    this.init();
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();
    osc.connect(gain);
    gain.connect(this.ctx.destination);
    osc.frequency.setValueAtTime(800, this.ctx.currentTime);
    osc.frequency.exponentialRampToValueAtTime(600, this.ctx.currentTime + 0.05);
    gain.gain.setValueAtTime(this.volume * 0.4, this.ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, this.ctx.currentTime + 0.08);
    osc.start(this.ctx.currentTime);
    osc.stop(this.ctx.currentTime + 0.08);
  }

  hover() {
    if (!this.enabled) return;
    this.init();
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();
    osc.connect(gain);
    gain.connect(this.ctx.destination);
    osc.type = 'sine';
    osc.frequency.setValueAtTime(1200, this.ctx.currentTime);
    gain.gain.setValueAtTime(this.volume * 0.15, this.ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, this.ctx.currentTime + 0.04);
    osc.start(this.ctx.currentTime);
    osc.stop(this.ctx.currentTime + 0.04);
  }

  drop() {
    if (!this.enabled) return;
    this.init();
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();
    osc.connect(gain);
    gain.connect(this.ctx.destination);
    osc.type = 'sine';
    osc.frequency.setValueAtTime(400, this.ctx.currentTime);
    osc.frequency.exponentialRampToValueAtTime(150, this.ctx.currentTime + 0.15);
    gain.gain.setValueAtTime(this.volume * 0.5, this.ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, this.ctx.currentTime + 0.2);
    osc.start(this.ctx.currentTime);
    osc.stop(this.ctx.currentTime + 0.2);
  }

  success() {
    if (!this.enabled) return;
    this.init();
    const notes = [523.25, 659.25, 783.99]; // C5, E5, G5
    notes.forEach((freq, i) => {
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.connect(gain);
      gain.connect(this.ctx.destination);
      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, this.ctx.currentTime);
      const startTime = this.ctx.currentTime + i * 0.08;
      gain.gain.setValueAtTime(0, startTime);
      gain.gain.linearRampToValueAtTime(this.volume * 0.3, startTime + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.001, startTime + 0.3);
      osc.start(startTime);
      osc.stop(startTime + 0.3);
    });
  }

  error() {
    if (!this.enabled) return;
    this.init();
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();
    osc.connect(gain);
    gain.connect(this.ctx.destination);
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(150, this.ctx.currentTime);
    osc.frequency.exponentialRampToValueAtTime(80, this.ctx.currentTime + 0.15);
    gain.gain.setValueAtTime(this.volume * 0.4, this.ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, this.ctx.currentTime + 0.2);
    osc.start(this.ctx.currentTime);
    osc.stop(this.ctx.currentTime + 0.2);
  }

  search() {
    if (!this.enabled) return;
    this.init();
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();
    const filter = this.ctx.createBiquadFilter();
    osc.connect(filter);
    filter.connect(gain);
    gain.connect(this.ctx.destination);
    osc.type = 'sawtooth';
    filter.type = 'lowpass';
    filter.frequency.setValueAtTime(2000, this.ctx.currentTime);
    filter.frequency.exponentialRampToValueAtTime(200, this.ctx.currentTime + 0.2);
    osc.frequency.setValueAtTime(800, this.ctx.currentTime);
    osc.frequency.exponentialRampToValueAtTime(400, this.ctx.currentTime + 0.15);
    gain.gain.setValueAtTime(this.volume * 0.15, this.ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, this.ctx.currentTime + 0.2);
    osc.start(this.ctx.currentTime);
    osc.stop(this.ctx.currentTime + 0.2);
  }
}

const audio = new AudioEngine();

// ===================================
// API Client
// ===================================

const api = {
  async upload(files) {
    const formData = new FormData();
    files.forEach(file => formData.append('files', file));
    const response = await fetch('/api/upload', { method: 'POST', body: formData });
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Upload failed');
    }
    return response.json();
  },

  async getPhotos(limit = 100, offset = 0) {
    const response = await fetch(`/api/photos?limit=${limit}&offset=${offset}`);
    if (!response.ok) throw new Error('Failed to fetch photos');
    return response.json();
  },

  async search(query, limit = 50) {
    const response = await fetch(`/api/search?q=${encodeURIComponent(query)}&limit=${limit}`);
    if (!response.ok) throw new Error('Search failed');
    return response.json();
  },

  async deletePhoto(photoId) {
    const response = await fetch(`/api/photo/${photoId}`, { method: 'DELETE' });
    if (!response.ok) throw new Error('Failed to delete photo');
    return response.json();
  },

  async getHealth() {
    const response = await fetch('/health');
    if (!response.ok) throw new Error('Health check failed');
    return response.json();
  }
};

// ===================================
// Toast Notifications
// ===================================

function showToast(message, type = 'info', duration = 3000) {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => {
    toast.classList.add('toast-exit');
    setTimeout(() => toast.remove(), 300);
  }, duration);
}

// ===================================
// Spring Physics System
// ===================================

const msPerAnimationStep = 4;

function spring(pos, v = 0, k = 290, b = 30) {
  return { pos, dest: pos, v, k, b };
}

function springStep(config) {
  const t = msPerAnimationStep / 1000;
  const { pos, dest, v, k, b } = config;
  const Fspring = -k * (pos - dest);
  const Fdamper = -b * v;
  const a = Fspring + Fdamper;
  const newV = v + a * t;
  const newPos = pos + newV * t;
  config.pos = newPos;
  config.v = newV;
}

function springGoToEnd(config) {
  config.pos = config.dest;
  config.v = 0;
}

function clamp(min, v, max) {
  return v > max ? max : v < min ? min : v;
}

// ===================================
// Layout Constants
// ===================================

const boxesGapX = 24, boxesGapY = 24;
const boxes1DGapX = 52, boxes1DGapY = 28;
const windowPaddingTop = 40; // Top margin for gallery
const gapTopPeek = 40;
const hitArea1DSizeX = 100;

function colsBoxMaxSizeXF(containerSizeX) {
  const boxMinSizeX = 220;
  const cols = clamp(1, Math.floor((containerSizeX - boxesGapX) / (boxMinSizeX + boxesGapX)), 7);
  const boxMaxSizeX = (containerSizeX - boxesGapX - cols * boxesGapX) / cols;
  return { cols, boxMaxSizeX };
}

const isSafari = navigator.userAgent.includes('Safari') && !navigator.userAgent.includes('Chrome');
if (isSafari) {
  document.body.style.contain = 'layout';
  document.body.style.width = '100vw';
  document.body.style.height = '100vh';
}

// ===================================
// Gallery State
// ===================================

let scheduledRender = false;
let animatedUntilTime = null;
let reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
let anchor = 0;
let windowSizeX = document.documentElement.clientWidth;
let scrollY = isSafari ? document.body.scrollTop : window.scrollY;
let pointer = { x: -Infinity, y: -Infinity };
let events = { keydown: null, click: null, mousemove: null };
let data = []; // Gallery items with spring physics
let isSearchMode = false;
let searchQuery = '';

// Dummy placeholder for scroll height
let dummyPlaceholder = document.createElement('div');
dummyPlaceholder.style.position = 'absolute';
dummyPlaceholder.style.width = '1px';
document.body.append(dummyPlaceholder);

// ===================================
// Schedule Render Loop
// ===================================

function scheduleRender() {
  if (scheduledRender) return;
  scheduledRender = true;
  requestAnimationFrame(function renderAndMaybeScheduleAnotherRender(now) {
    scheduledRender = false;
    if (render(now)) scheduleRender();
  });
}

// ===================================
// Photo Data Management
// ===================================

function createPhotoNode(photo, index, boxMaxSizeX, imgMaxSizeY, cols, windowSizeY) {
  const ar = photo.width / photo.height;
  const sizeX = Math.min(photo.width, boxMaxSizeX, imgMaxSizeY * ar);
  const sizeY = sizeX / ar;

  let node = document.createElement('div');
  node.className = 'box';
  node.dataset.id = photo.id;
  
  // Use thumbnail as background for double-buffering
  const thumbUrl = photo.filepath.replace('/uploads/', '/uploads/thumb_') || photo.filepath;
  node.style.backgroundImage = `url(${photo.filepath})`;

  let img = document.createElement('img');
  img.style.display = 'none'; // Hidden until 1D mode loads full res

  // Score badge (for search results)
  let scoreBadge = document.createElement('div');
  scoreBadge.className = 'score-badge';
  if (photo.score !== undefined) {
    scoreBadge.textContent = `${Math.round(photo.score * 100)}%`;
  } else {
    scoreBadge.classList.add('hidden');
  }

  node.append(img, scoreBadge);

  return {
    id: photo.id,
    filepath: photo.filepath,
    score: photo.score,
    naturalSizeX: photo.width,
    naturalSizeY: photo.height,
    ar,
    sizeX: spring(sizeX),
    sizeY: spring(sizeY),
    x: spring(Math.floor(index / cols) * -windowSizeX - windowSizeX),
    y: spring(windowSizeY + Math.floor(index / cols) * imgMaxSizeY),
    scale: spring(1),
    fxFactor: spring(1),
    node,
  };
}

function loadPhotosIntoGallery(photos) {
  // Remove existing nodes
  data.forEach(d => {
    if (d.node.parentNode) d.node.parentNode.removeChild(d.node);
  });

  const windowSizeY = document.documentElement.clientHeight;
  const { cols, boxMaxSizeX } = colsBoxMaxSizeXF(windowSizeX);
  const imgMaxSizeY = boxMaxSizeX + 100;

  data = photos.map((photo, i) => createPhotoNode(photo, i, boxMaxSizeX, imgMaxSizeY, cols, windowSizeY));

  // Update photo count
  document.getElementById('count-number').textContent = photos.length;

  // Update empty state
  const emptyState = document.getElementById('empty-state');
  if (photos.length === 0) {
    emptyState.classList.add('active');
  } else {
    emptyState.classList.remove('active');
  }

  // Reset anchor and scroll
  anchor = 0;
  scrollY = 0;
  if (isSafari) document.body.scrollTop = 0;
  else window.scrollTo({ top: 0 });

  scheduleRender();
}

// ===================================
// Hit Testing
// ===================================

function hitTest2DMode(data, pointerX, pointerY) {
  for (let i = 0; i < data.length; i++) {
    let { x, y, sizeX, sizeY } = data[i];
    if (x.dest <= pointerX && pointerX < x.dest + sizeX.dest &&
        y.dest <= pointerY && pointerY < y.dest + sizeY.dest) {
      return i;
    }
  }
  return null;
}

function hitTest1DMode(data, focused, windowSizeX, pointerX) {
  return focused > 0 && 0 <= pointerX && pointerX <= hitArea1DSizeX ? Math.max(0, focused - 1)
    : focused < data.length - 1 && pointerX >= windowSizeX - hitArea1DSizeX ? Math.min(data.length - 1, focused + 1)
    : null;
}

// ===================================
// Main Render Loop
// ===================================

function render(now) {
  if (data.length === 0) return false;

  // Process events
  const inputCode = events.keydown?.code ?? null;
  let clickedTarget = null;
  if (events.click != null) {
    clickedTarget = events.click.target;
    pointer.x = events.click.clientX;
    pointer.y = events.click.clientY;
  }
  if (events.mousemove != null) {
    pointer.x = events.mousemove.clientX;
    pointer.y = events.mousemove.clientY;
  }

  // Batched DOM reads
  const newWindowSizeX = document.documentElement.clientWidth;
  const windowSizeY = document.documentElement.clientHeight;
  const animationDisabled = reducedMotion.matches;
  const currentScrollY = isSafari ? document.body.scrollTop : window.scrollY;
  const currentScrollX = isSafari ? document.body.scrollLeft : window.scrollX;
  const hashImgId = window.location.hash.slice(1);

  let focused = null;
  for (let i = 0; i < data.length; i++) {
    if (data[i].id === hashImgId) focused = i;
  }

  const pointerXLocal = pointer.x + currentScrollX;
  const pointerYLocal = pointer.y + currentScrollY;

  // Handle inputs
  let newFocused =
    inputCode === 'Escape' ? null
    : (inputCode === 'ArrowLeft' || inputCode === 'ArrowRight') && focused == null ? 0
    : inputCode === 'ArrowLeft' ? Math.max(0, focused - 1)
    : inputCode === 'ArrowRight' ? Math.min(data.length - 1, focused + 1)
    : focused;

  if (clickedTarget != null) {
    // Check if click is inside UI elements - ignore gallery clicks
    const uploadWrapper = document.querySelector('.upload-wrapper');
    const spotlightOverlay = document.getElementById('spotlight-overlay');
    if ((uploadWrapper && uploadWrapper.contains(clickedTarget)) ||
        (spotlightOverlay && spotlightOverlay.contains(clickedTarget))) {
      // Ignore - let UI elements handle their own clicks
    } else if (focused == null) {
      const hit = hitTest2DMode(data, pointerXLocal, pointerYLocal);
      if (hit != null) {
        newFocused = hit;
        audio.click();
      }
    } else {
      const hit = hitTest1DMode(data, focused, newWindowSizeX, pointerXLocal);
      if (hit != null) {
        newFocused = hit;
        audio.click();
      } else {
        // Clicked on focused image or empty area - dismiss
        newFocused = null;
        audio.click();
      }
    }
  }

  // Calculate layout
  const { cols, boxMaxSizeX } = colsBoxMaxSizeXF(newWindowSizeX);
  let boxes2DSizeX = [], boxes2DSizeY = [], rowsTop = [windowPaddingTop];

  // First pass: calculate dimensions and row heights
  {
    let rowMaxSizeY = 0;
    for (let i = 0; i < data.length; i++) {
      let d = data[i];
      const imgMaxSizeY =
        d.ar === 1 ? boxMaxSizeX * 0.85
        : d.ar < 1 ? boxMaxSizeX * 1.05
        : boxMaxSizeX;
      const sizeX = Math.min(d.naturalSizeX, boxMaxSizeX, imgMaxSizeY * d.ar);
      const sizeY = sizeX / d.ar;
      boxes2DSizeX.push(sizeX);
      boxes2DSizeY.push(sizeY);
      rowMaxSizeY = Math.max(rowMaxSizeY, sizeY);
      if (i % cols === cols - 1 || i === data.length - 1) {
        rowsTop.push(rowsTop.at(-1) + rowMaxSizeY + boxesGapY);
        rowMaxSizeY = 0;
      }
    }
  }

  let cursor;
  let newAnchor = anchor;
  let adjustedScrollTop = currentScrollY;
  const hoverMagnetFactor = 40;

  if (newFocused == null) {
    // 2D mode
    if (focused != null) {
      const focusedTop = rowsTop[Math.floor(focused / cols)];
      if (focusedTop <= currentScrollY || focusedTop + boxes2DSizeY[focused] >= currentScrollY + windowSizeY) {
        adjustedScrollTop = focusedTop - boxesGapY - gapTopPeek;
      }
    }

    for (let i = 0; i < data.length; i++) {
      let d = data[i];
      const sizeX = boxes2DSizeX[i], sizeY = boxes2DSizeY[i];
      const currentRow = Math.floor(i / cols);
      const rowMaxSizeY = rowsTop[currentRow + 1] - boxesGapY - rowsTop[currentRow];
      d.sizeX.dest = sizeX;
      d.sizeY.dest = sizeY;
      d.x.dest = boxesGapX + (boxMaxSizeX + boxesGapX) * (i % cols) + (boxMaxSizeX - sizeX) / 2;
      d.y.dest = rowsTop[currentRow] + (rowMaxSizeY - sizeY) / 2;
      d.scale.dest = 1;
      d.fxFactor.dest = 1;
    }

    const hit = hitTest2DMode(data, pointerXLocal, pointerYLocal);
    if (hit == null) {
      cursor = 'auto';
    } else {
      cursor = 'zoom-in';
      let { x, y, sizeX, sizeY, scale } = data[hit];
      x.dest += (pointerXLocal - (x.dest + sizeX.dest / 2)) / hoverMagnetFactor;
      y.dest += (pointerYLocal - (y.dest + sizeY.dest / 2)) / hoverMagnetFactor;
      scale.dest = 1.02;
    }

    const anchorY = data[anchor]?.y.dest - gapTopPeek ?? 0;
    if (newWindowSizeX !== windowSizeX) adjustedScrollTop = Math.max(0, anchorY);
    if (adjustedScrollTop !== scrollY && Math.abs(anchorY - adjustedScrollTop) > windowSizeY / 10) {
      for (newAnchor = 0; newAnchor < data.length; newAnchor += cols) {
        let d = data[newAnchor];
        if (d.y.dest + d.sizeY.dest - adjustedScrollTop > windowSizeY / 5) break;
      }
    }
  } else {
    // 1D mode (lightbox)
    const img1DSizeY = windowSizeY - windowPaddingTop - boxes1DGapY;
    const box1DMaxSizeX = newWindowSizeX - boxes1DGapX * 2 - hitArea1DSizeX * 2;

    let currentLeft = hitArea1DSizeX + boxes1DGapX;
    for (let i = newFocused - 1; i >= 0; i--) {
      let d = data[i];
      const imgSizeX = Math.min(d.naturalSizeX, box1DMaxSizeX, img1DSizeY * d.ar) * 0.7;
      currentLeft -= imgSizeX + boxes1DGapX;
    }

    const edgeRubberBandVelocityX =
      inputCode === 'ArrowLeft' && focused === 0 ? 2 * 1000
      : inputCode === 'ArrowRight' && focused === data.length - 1 ? -2 * 1000
      : 0;

    for (let i = 0; i < data.length; i++) {
      let d = data[i];
      const imgSizeX = Math.min(d.naturalSizeX, box1DMaxSizeX, img1DSizeY * d.ar) * (i === newFocused ? 1 : 0.7);
      const boxSizeY = imgSizeX / d.ar;
      d.sizeX.dest = imgSizeX;
      d.sizeY.dest = boxSizeY;
      d.y.dest = Math.max(windowPaddingTop, (windowSizeY - boxSizeY) / 2) + adjustedScrollTop;
      d.x.dest = i === newFocused ? (newWindowSizeX - imgSizeX) / 2 : currentLeft;
      d.x.v += edgeRubberBandVelocityX / (i === newFocused ? 1 : 4);
      d.scale.dest = 1;
      d.fxFactor.dest = i === newFocused ? 1 : 0.2;

      currentLeft = i === newFocused ? newWindowSizeX - hitArea1DSizeX : currentLeft + imgSizeX + boxes1DGapX;
    }

    const hit = hitTest1DMode(data, newFocused, newWindowSizeX, pointerXLocal);
    if (hit == null) {
      cursor = 'zoom-out';
    } else {
      cursor = 'zoom-in';
      let { x, y, sizeX, sizeY, scale, fxFactor } = data[hit];
      x.dest += (pointerXLocal - (x.dest + sizeX.dest / 2)) / hoverMagnetFactor;
      y.dest += (pointerYLocal - (y.dest + sizeY.dest / 2)) / hoverMagnetFactor;
      scale.dest = 1.02;
      fxFactor.dest = 0.5;
    }
  }

  // Adjust positions for scroll changes
  for (let { y } of data) y.pos += adjustedScrollTop - currentScrollY;

  // Run animation
  let newAnimatedUntilTime = animatedUntilTime ?? now;
  const steps = Math.floor((now - newAnimatedUntilTime) / msPerAnimationStep);
  newAnimatedUntilTime += steps * msPerAnimationStep;
  let stillAnimating = false;

  const springForEach = (f) => {
    for (let d of data) {
      f(d.sizeX); f(d.sizeY); f(d.x); f(d.y); f(d.scale); f(d.fxFactor);
    }
  };

  if (animationDisabled) {
    springForEach(springGoToEnd);
  } else {
    springForEach(s => {
      for (let i = 0; i < steps; i++) springStep(s);
      if (Math.abs(s.v) < 0.01 && Math.abs(s.dest - s.pos) < 0.01) springGoToEnd(s);
      else stillAnimating = true;
    });
  }

  // Render DOM
  const browserUIMaxSizeTop = 100, browserUIMaxSizeBottom = 150;
  for (let i = 0; i < data.length; i++) {
    let d = data[i];
    let { node } = d;
    let img = node.children[0];
    let scoreBadge = node.children[1];

    if (
      d.y.pos - adjustedScrollTop <= windowSizeY + browserUIMaxSizeBottom &&
      d.y.pos + d.sizeY.pos - adjustedScrollTop >= -browserUIMaxSizeTop &&
      d.x.pos <= newWindowSizeX &&
      d.x.pos + d.sizeX.pos >= 0
    ) {
      node.style.width = `${d.sizeX.pos}px`;
      node.style.height = `${d.sizeY.pos}px`;
      node.style.transform = `translate3d(${d.x.pos}px,${d.y.pos}px,0) scale(${d.scale.pos})`;
      node.style.filter = newFocused != null && (i === newFocused - 1 || i === newFocused || i === newFocused + 1)
        ? `brightness(${d.fxFactor.pos * 100}%) blur(${Math.max(0, 6 - d.fxFactor.pos * 6)}px)`
        : `brightness(${d.fxFactor.pos * 100}%)`;

      if (i === newFocused) {
        node.style.zIndex = data.length + 1;
        img.style.display = 'block';
        // Load full res in 1D mode
        if (!stillAnimating && img.src !== d.filepath) {
          img.src = d.filepath;
        }
      } else {
        node.style.zIndex = i + 1;
        img.style.display = 'none';
      }

      if (node.parentNode == null) document.body.appendChild(node);
    } else if (node.parentNode != null) {
      document.body.removeChild(node);
    }
  }

  document.body.style.cursor = cursor;
  document.body.style.overflowY = newFocused == null ? 'auto' : 'hidden';
  dummyPlaceholder.style.height = `${rowsTop.at(-1)}px`;

  // Update state
  if (adjustedScrollTop !== currentScrollY) {
    (isSafari ? document.body : window).scrollTo({ top: adjustedScrollTop });
  }
  if (newFocused !== focused) {
    const newHash = newFocused == null ? '' : '#' + data[newFocused].id;
    window.history.pushState(null, '', `${window.location.pathname}${window.location.search}${newHash}`);
  }

  events.keydown = events.click = events.mousemove = null;
  animatedUntilTime = stillAnimating ? newAnimatedUntilTime : null;
  anchor = newAnchor;
  windowSizeX = newWindowSizeX;
  scrollY = adjustedScrollTop;

  return stillAnimating;
}

// ===================================
// Event Listeners
// ===================================

window.addEventListener('resize', () => scheduleRender());
window.addEventListener('scroll', () => scheduleRender(), true);
window.addEventListener('popstate', () => scheduleRender());
window.addEventListener('keydown', (e) => {
  const spotlightInput = document.getElementById('spotlight-input');
  // Don't capture keyboard events when typing in search input
  if (document.activeElement === spotlightInput) return;
  
  // Open Spotlight with F key
  if (e.key === 'f' || e.key === 'F') {
    e.preventDefault();
    openSpotlight();
    return;
  }
  
  events.keydown = e;
  scheduleRender();
});
window.addEventListener('click', (e) => { events.click = e; scheduleRender(); });
window.addEventListener('mousemove', (e) => { events.mousemove = e; scheduleRender(); });

// ===================================
// Spotlight Search
// ===================================

const spotlightOverlay = document.getElementById('spotlight-overlay');
const spotlightInput = document.getElementById('spotlight-input');
const spotlightResults = document.getElementById('spotlight-results');
const spotlightLoading = document.getElementById('spotlight-loading');
const spotlightResultsText = document.getElementById('spotlight-results-text');
const spotlightResultsQuery = document.getElementById('spotlight-results-query');
const spotlightResultsCount = document.getElementById('spotlight-results-count');
const searchHint = document.getElementById('search-hint');

let spotlightOpen = false;

function openSpotlight() {
  spotlightOpen = true;
  spotlightOverlay.classList.add('active');
  searchHint.classList.add('hidden');
  spotlightInput.value = '';
  spotlightResults.classList.remove('active');
  spotlightLoading.classList.remove('active');
  spotlightResultsText.style.display = 'none';
  setTimeout(() => spotlightInput.focus(), 50);
  audio.click();
}

function closeSpotlight() {
  spotlightOpen = false;
  spotlightOverlay.classList.remove('active');
  searchHint.classList.remove('hidden');
  spotlightInput.blur();
  audio.click();
}

async function performSearch(query) {
  if (!query.trim()) {
    return;
  }

  isSearchMode = true;
  searchQuery = query;

  spotlightResults.classList.add('active');
  spotlightLoading.classList.add('active');
  spotlightResultsText.style.display = 'none';
  audio.search();

  try {
    const results = await api.search(query);

    spotlightLoading.classList.remove('active');
    spotlightResultsText.style.display = 'block';
    spotlightResultsQuery.textContent = `"${query}"`;
    spotlightResultsCount.textContent = `${results.count} result${results.count !== 1 ? 's' : ''}`;

    // Convert API results to gallery format
    const photos = results.results.map(r => ({
      id: r.id,
      filepath: r.filepath,
      width: r.width || 800,
      height: r.height || 600,
      score: r.score
    }));

    loadPhotosIntoGallery(photos);

    if (results.count > 0) {
      audio.success();
    }

    // Close spotlight after showing results briefly
    setTimeout(() => {
      closeSpotlight();
    }, 800);

  } catch (error) {
    console.error('Search error:', error);
    showToast('Search failed. Please try again.', 'error');
    audio.error();
    spotlightLoading.classList.remove('active');
    spotlightResults.classList.remove('active');
  }
}

async function clearSearch() {
  isSearchMode = false;
  searchQuery = '';
  await loadAllPhotos();
}

// Spotlight event listeners
spotlightInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') {
    e.preventDefault();
    e.stopPropagation();
    performSearch(spotlightInput.value);
  } else if (e.key === 'Escape') {
    e.preventDefault();
    e.stopPropagation();
    closeSpotlight();
    if (isSearchMode) {
      clearSearch();
    }
  }
});

// Close spotlight when clicking outside
spotlightOverlay.addEventListener('click', (e) => {
  if (e.target === spotlightOverlay) {
    closeSpotlight();
  }
});

// ===================================
// Control Card: Upload
// ===================================

const uploadZone = document.getElementById('upload-zone');
const fileInput = document.getElementById('file-input');
const uploadProgress = document.getElementById('upload-progress');
const progressFill = document.getElementById('progress-fill');
const progressText = document.getElementById('progress-text');

async function handleUpload(files) {
  if (files.length === 0) return;

  audio.drop();
  uploadProgress.classList.add('active');
  progressFill.style.width = '0%';
  progressText.textContent = `Uploading ${files.length} photo${files.length > 1 ? 's' : ''}...`;

  let progress = 0;
  const progressInterval = setInterval(() => {
    progress = Math.min(progress + Math.random() * 15, 90);
    progressFill.style.width = `${progress}%`;
  }, 200);

  try {
    const result = await api.upload(files);

    clearInterval(progressInterval);
    progressFill.style.width = '100%';
    progressText.textContent = 'Processing complete!';

    audio.success();
    showToast(`Uploaded ${result.photos.length} photo${result.photos.length > 1 ? 's' : ''}!`, 'success');

    setTimeout(() => {
      uploadProgress.classList.remove('active');
      loadAllPhotos();
    }, 800);
  } catch (error) {
    console.error('Upload error:', error);
    clearInterval(progressInterval);
    uploadProgress.classList.remove('active');
    audio.error();
    showToast(error.message || 'Upload failed', 'error');
  }
}

uploadZone.addEventListener('dragover', (e) => {
  e.preventDefault();
  e.stopPropagation();
  uploadZone.classList.add('drag-over');
});

uploadZone.addEventListener('dragleave', (e) => {
  e.preventDefault();
  e.stopPropagation();
  uploadZone.classList.remove('drag-over');
});

uploadZone.addEventListener('drop', (e) => {
  e.preventDefault();
  e.stopPropagation();
  uploadZone.classList.remove('drag-over');

  const files = Array.from(e.dataTransfer.files).filter(f => f.type.startsWith('image/'));
  if (files.length > 0) {
    handleUpload(files);
  }
});

uploadZone.addEventListener('click', (e) => {
  e.stopPropagation();
  audio.click();
});

fileInput.addEventListener('change', (e) => {
  const files = Array.from(e.target.files);
  if (files.length > 0) {
    handleUpload(files);
  }
  e.target.value = '';
});

// ===================================
// Initial Load
// ===================================

async function loadAllPhotos() {
  try {
    const photos = await api.getPhotos();

    // Ensure photos have width/height (estimate from API or default)
    const normalizedPhotos = photos.map(p => ({
      id: p.id,
      filepath: p.filepath,
      width: p.width || 800,
      height: p.height || 600,
      score: undefined
    }));

    loadPhotosIntoGallery(normalizedPhotos);
  } catch (error) {
    console.error('Failed to load photos:', error);
    showToast('Failed to load photos', 'error');
    document.getElementById('empty-state').classList.add('active');
  }
}

async function init() {
  await loadAllPhotos();

  try {
    const health = await api.getHealth();
    document.getElementById('count-number').textContent = health.photos_count;
  } catch (e) {
    console.warn('Health check failed');
  }
}

// ===================================
// Start App
// ===================================

init();
