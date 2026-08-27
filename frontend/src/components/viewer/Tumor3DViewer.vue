<template>
  <div class="tumor3d-viewer" :class="{ focused: isFocused }" @mouseenter="isFocused = true" @mouseleave="isFocused = false">
    <canvas v-show="ready" ref="canvasRef" />

    <!-- 加载浮层 -->
    <div v-if="loading && !error" class="t3d-overlay">
      <el-icon class="is-loading"><Loading /></el-icon>
      <span>{{ progressText }}</span>
    </div>

    <!-- 错误 / 不支持浮层 -->
    <div v-else-if="error || !webglSupported" class="t3d-overlay t3d-error">
      <el-icon><WarningFilled /></el-icon>
      <span>{{ error || '当前环境不支持 WebGL，无法展示 3D 视图' }}</span>
    </div>

    <!-- 空肿瘤提示 -->
    <div v-else-if="emptyVolume" class="t3d-overlay">
      <el-icon><InfoFilled /></el-icon>
      <span>该病例无可见肿瘤标签</span>
    </div>

    <!-- 左上角信息条 -->
    <div v-if="ready && !emptyVolume" class="t3d-info-bar">
      <span>3D 表面网格</span>
      <span class="mono">降采样×{{ header?.downsample ?? 2 }}</span>
    </div>

    <!-- 区域控制 -->
    <div v-if="ready && !emptyVolume" class="t3d-controls" @pointerdown.stop>
      <div v-for="st in structures" :key="st.key" class="region-row" :title="`${st.name}：显隐与透明度`">
        <input v-model="st.visible" type="checkbox" class="region-check" />
        <span class="region-chip" :style="{ background: st.color }" />
        <span class="region-name">{{ st.name }}</span>
        <el-slider
          v-model="st.opacity"
          size="small"
          :min="0.05"
          :max="1"
          :step="0.05"
          :show-tooltip="false"
          class="region-opacity"
          :disabled="!st.visible"
        />
      </div>
      <label class="section-row" title="参考面叠加当前切位的 MRI 切片">
        <input v-model="showMri" type="checkbox" class="region-check" />
        <span class="section-text">MRI 参考面</span>
      </label>
      <label class="section-row" title="保留索引低侧做剖面观察">
        <input v-model="sectionEnabled" type="checkbox" class="region-check" />
        <span class="section-text">沿参考面剖开</span>
      </label>
      <button class="reset-btn" title="回到默认视角" @click.stop="resetCamera">⌖ 重置视角</button>
    </div>

    <div v-if="ready && !emptyVolume && isFocused" class="t3d-hint">
      拖拽彩色平面裁剪，与三视图滑块双向联动
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, shallowRef, watch } from 'vue'
import { InfoFilled, Loading, WarningFilled } from '@element-plus/icons-vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import {
  fetchCaseMesh,
  fetchPredictionMesh,
  parseMeshPayload,
  type Crosshair3,
  type MeshHeader,
  type RegionKey,
} from '../../api/mesh'
import { fetchSlice } from '../../api/cases'
import { getPredictionSlice } from '../../api/predict'

type AxisName = 'axial' | 'coronal' | 'sagittal'

const props = defineProps<{
  source: 'case' | 'prediction'
  /** source=case 时必填 */
  caseId?: string
  expId?: string
  /** source=prediction 时必填 */
  predictionId?: string
  crosshair: Crosshair3
  /** MRI 参考面纹理使用的模态 */
  modality?: string
}>()

const emit = defineEmits<{
  (e: 'update:crosshair', v: Crosshair3): void
  (e: 'meta', header: MeshHeader): void
}>()

// ===== UI 状态 =====
const canvasRef = ref<HTMLCanvasElement | null>(null)
const loading = ref(false)
const error = ref('')
const isFocused = ref(false)
const webglSupported = ref(true)
const emptyVolume = ref(false)
const header = shallowRef<MeshHeader | null>(null)
const ready = computed(() => !!header.value && !loading.value && !error.value)
const progressText = ref('正在生成 3D 网格...')
const showMri = ref(true)
const sectionEnabled = ref(false)

interface StructureState {
  key: RegionKey
  name: string
  color: string
  visible: boolean
  opacity: number
}
const structures = reactive<StructureState[]>([])

// ===== three.js 对象（非响应式）=====
let renderer: THREE.WebGLRenderer | null = null
let scene: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let controls: OrbitControls | null = null
let tumorGroup: THREE.Group | null = null
let resizeObserver: ResizeObserver | null = null
let frameId = 0
let loadSeq = 0

// 裁剪平面固定三枚（世界坐标系，几何体不整体平移），材质只引用同一数组实例。
// 法向取负轴方向：保留 signed distance = n·p + c ≥ 0，即保留索引 ≤ crosshair 的低侧。
const clipPlanes = [
  new THREE.Plane(new THREE.Vector3(0, 0, -1), 1e6), // axial：保留 z ≤ 边界
  new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e6), // coronal：保留 y ≤ 边界
  new THREE.Plane(new THREE.Vector3(-1, 0, 0), 1e6), // sagittal：保留 x ≤ 边界
]

const AXIS_DIRS: Record<AxisName, THREE.Vector3> = {
  axial: new THREE.Vector3(0, 0, 1),
  coronal: new THREE.Vector3(0, 1, 0),
  sagittal: new THREE.Vector3(1, 0, 0),
}
const HANDLE_COLOR: Record<AxisName, number> = {
  axial: 0xe0a030,
  coronal: 0x3e9bd6,
  sagittal: 0xb05fc1,
}

// ===== 场景初始化 =====
function initScene() {
  const canvas = canvasRef.value!
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true })
  } catch {
    webglSupported.value = false
    return
  }
  renderer.localClippingEnabled = true

  scene = new THREE.Scene()
  scene.background = new THREE.Color(0xf5f4f0)

  camera = new THREE.PerspectiveCamera(42, 1, 1, 4000)
  camera.position.set(260, 200, 320)

  controls = new OrbitControls(camera, canvas)
  controls.enableDamping = true
  controls.dampingFactor = 0.08
  controls.maxDistance = 1500

  scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8a80, 2.6))
  const key = new THREE.DirectionalLight(0xffffff, 1.9)
  key.position.set(300, 420, 260)
  scene.add(key)
  const fill = new THREE.DirectionalLight(0xffffff, 0.7)
  fill.position.set(-260, -160, -220)
  scene.add(fill)

  tumorGroup = new THREE.Group()
  scene.add(tumorGroup)

  resizeObserver = new ResizeObserver(resize)
  resizeObserver.observe(canvas.parentElement!)
  resize()
}

function resize() {
  const parent = canvasRef.value?.parentElement
  if (!renderer || !camera || !parent) return
  const w = Math.max(1, parent.clientWidth)
  const h = Math.max(1, parent.clientHeight)
  renderer.setSize(w, h, false)
  camera.aspect = w / h
  camera.updateProjectionMatrix()
}

function animate() {
  frameId = requestAnimationFrame(animate)
  controls?.update()
  renderer?.render(scene!, camera!)
}

// ===== 数据加载与网格构建 =====
async function loadMesh() {
  const seq = ++loadSeq
  if (props.source === 'case' && (!props.caseId || !props.expId)) return
  if (props.source === 'prediction' && !props.predictionId) return

  const firstLoad = structures.length === 0
  error.value = ''
  emptyVolume.value = false
  loading.value = true
  progressText.value = firstLoad ? '后端正在提取肿瘤表面（首次较慢）...' : '切换病例...'
  invalidateSliceTextures()

  try {
    const buffer =
      props.source === 'case'
        ? await fetchCaseMesh(props.caseId!, props.expId!)
        : await fetchPredictionMesh(props.predictionId!)
    if (seq !== loadSeq) return

    const parsed = parseMeshPayload(buffer)
    header.value = parsed.header
    emit('meta', parsed.header)
    rebuild(parsed)
  } catch (e: any) {
    if (seq !== loadSeq) return
    error.value =
      e?.response?.status === 404 ? '该病例/结果暂无网格数据' : e?.message || '加载 3D 网格失败'
    clearTumorGroup()
    header.value = null
  } finally {
    if (seq === loadSeq) loading.value = false
  }
}

function rebuild(parsed: ReturnType<typeof parseMeshPayload>) {
  clearTumorGroup()

  const previous = new Map(structures.map((s) => [s.key, s]))
  structures.length = 0
  for (const meta of parsed.header.structures) {
    const old = previous.get(meta.key)
    structures.push({
      key: meta.key,
      name: meta.name,
      color: meta.color,
      visible: old ? old.visible : true,
      opacity: old ? old.opacity : meta.key === 'wt' ? 0.3 : meta.key === 'tc' ? 0.55 : 0.95,
    })
  }

  let hasContent = false
  for (const key of ['wt', 'tc', 'et'] as RegionKey[]) {
    const geo = parsed.geometries[key]
    if (!geo) continue
    hasContent = true
    const st = structures.find((s) => s.key === key)!

    const geometry = new THREE.BufferGeometry()
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(Array.from(geo.positions), 3))
    geometry.setAttribute('normal', new THREE.Float32BufferAttribute(Array.from(geo.normals), 3))
    geometry.setIndex(new THREE.Uint32BufferAttribute(Array.from(geo.indices), 3))

    const material = new THREE.MeshPhongMaterial({
      color: st.color,
      shininess: 26,
      side: THREE.DoubleSide,
      transparent: st.opacity < 1,
      opacity: st.opacity,
      depthWrite: key === 'et',
      clippingPlanes: clipPlanes,
    })
    material.userData.structureKey = key

    const mesh = new THREE.Mesh(geometry, material)
    mesh.renderOrder = key === 'wt' ? 2 : key === 'tc' ? 1 : 0
    tumorGroup!.add(mesh)
  }

  if (!hasContent) {
    emptyVolume.value = true
    return
  }

  buildClipHandles()
  syncCrosshairToScene()
  resetCamera()
}

function clearTumorGroup() {
  if (!tumorGroup) return
  for (const child of [...tumorGroup.children]) {
    const mesh = child as THREE.Mesh
    tumorGroup.remove(child)
    mesh.geometry?.dispose()
    ;(mesh.material as THREE.Material)?.dispose()
  }
}

// ===== 参考面（裁剪手柄）：显式四角构建，尺寸=真实体积范围，可贴 MRI 纹理 =====

/** 用三个角点构建双面平面：p00=(u0,v0)，p10=(u1,v0)，p01=(u0,v1)。UV 完全由我们控制，无四元数歧义 */
function makeAnchoredPlane(p00: THREE.Vector3, p10: THREE.Vector3, p01: THREE.Vector3): THREE.BufferGeometry {
  const geo = new THREE.BufferGeometry()
  const p11 = new THREE.Vector3().copy(p10).add(p01).sub(p00)
  const verts = new Float32Array([
    p00.x, p00.y, p00.z,
    p10.x, p10.y, p10.z,
    p11.x, p11.y, p11.z,
    p01.x, p01.y, p01.z,
  ])
  // v=1 在图像顶部方向；CanvasTexture flipY=true 时 uv(0,1) 采样画布第 0 行
  const uvs = new Float32Array([0, 0, 1, 0, 1, 1, 0, 1])
  geo.setAttribute('position', new THREE.BufferAttribute(verts, 3))
  geo.setAttribute('uv', new THREE.BufferAttribute(uvs, 2))
  geo.setIndex([0, 1, 2, 0, 2, 3])
  geo.computeVertexNormals()
  return geo
}

/**
 * 三平面的世界角点定义。约定"从各正轴向原点看去时纹理呈正立"：
 * - axial(⊥Z)：u 沿 X(W)=切片列，v 沿 Y(H)=切片行（行 0 在 Y=0 顶）
 * - coronal(⊥Y)：u 沿 X(W)=列，v 沿 Z(D)=行（行 0 在 Z=0）
 * - sagittal(⊥X)：u 沿 Y(H)=切片列，v 沿 Z(D)=行（行 0 在 Z=0）
 * 后端切片行序均为 [D 或 H 维在前]，与上述一一对应。
 */
function planeCorners(axis: AxisName, ch: Crosshair3): [THREE.Vector3, THREE.Vector3, THREE.Vector3] {
  const scale = worldScale()
  const [D, H, W] = header.value?.dims ?? [256, 256, 256]
  const sx = W * scale[0]
  const sy = H * scale[1]
  const sz = D * scale[2]
  if (axis === 'axial') {
    const zc = (ch.axial + 0.5) * scale[2]
    return [
      new THREE.Vector3(0, sy, zc),
      new THREE.Vector3(sx, sy, zc),
      new THREE.Vector3(0, 0, zc),
    ]
  }
  if (axis === 'coronal') {
    const yc = (ch.coronal + 0.5) * scale[1]
    return [
      new THREE.Vector3(0, yc, sz),
      new THREE.Vector3(sx, yc, sz),
      new THREE.Vector3(0, yc, 0),
    ]
  }
  const xc = (ch.sagittal + 0.5) * scale[0]
  return [
    new THREE.Vector3(xc, 0, sz),
    new THREE.Vector3(xc, sy, sz),
    new THREE.Vector3(xc, 0, 0),
  ]
}

function buildClipHandles() {
  for (const axis of ['axial', 'coronal', 'sagittal'] as AxisName[]) {
    const geo = makeAnchoredPlane(...planeCorners(axis, props.crosshair))
    const mat = new THREE.MeshBasicMaterial({
      color: HANDLE_COLOR[axis],
      transparent: true,
      opacity: showMri.value ? 0.08 : 0.06,
      side: THREE.DoubleSide,
      depthWrite: false,
    })
    const handle = new THREE.Mesh(geo, mat)
    handle.userData.clipAxis = axis
    // 彩色边框增强可视性（子节点随几何重建一起刷新）
    handle.add(
      new THREE.LineSegments(
        new THREE.EdgesGeometry(geo),
        new THREE.LineBasicMaterial({ color: HANDLE_COLOR[axis], transparent: true, opacity: 0.4 }),
      ),
    )
    tumorGroup!.add(handle)
  }
  syncCrosshairToScene()
  refreshAllSliceTextures()
}

/** 体素索引 → 世界坐标的每轴缩放 */
function worldScale(): [number, number, number] {
  const s = header.value?.spacing ?? [1, 1, 1]
  return [s[2], s[1], s[0]]
}

/** 把页面级 crosshair 同步到裁剪平面常量并用绝对角点重建参考面几何 */
function syncCrosshairToScene() {
  const scale = worldScale()
  const ch = props.crosshair

  if (!sectionEnabled.value) {
    for (const p of clipPlanes) p.constant = 1e6
  } else {
    clipPlanes[0].constant = (ch.axial + 0.5) * scale[2]
    clipPlanes[1].constant = (ch.coronal + 0.5) * scale[1]
    clipPlanes[2].constant = (ch.sagittal + 0.5) * scale[0]
  }

  for (const handle of tumorGroup?.children ?? []) {
    const mesh = handle as THREE.Mesh
    const axis = mesh.userData?.clipAxis as AxisName | undefined
    if (!axis || !(mesh instanceof THREE.Mesh)) continue
    const oldGeo = mesh.geometry
    mesh.geometry = makeAnchoredPlane(...planeCorners(axis, ch))
    oldGeo.dispose()
    // 同步重建彩色边框（角点几何为绝对世界坐标，mesh 位置恒为零）
    const oldBorder = mesh.children[0] as THREE.LineSegments | undefined
    if (oldBorder instanceof THREE.LineSegments) {
      mesh.remove(oldBorder)
      oldBorder.geometry.dispose()
      ;(oldBorder.material as THREE.Material).dispose()
    }
    mesh.add(
      new THREE.LineSegments(
        new THREE.EdgesGeometry(mesh.geometry),
        new THREE.LineBasicMaterial({ color: HANDLE_COLOR[axis], transparent: true, opacity: 0.4 }),
      ),
    )
  }
}

// 结构显隐/透明度 → 材质属性联动
watch(
  structures,
  () => {
    if (!tumorGroup) return
    for (const child of tumorGroup.children) {
      const mesh = child as THREE.Mesh
      const key =
        mesh.material instanceof THREE.MeshPhongMaterial
          ? ((mesh.material as any).userData?.structureKey as RegionKey | undefined)
          : undefined
      if (!key) continue
      const st = structures.find((s) => s.key === key)
      if (!st) continue
      mesh.visible = st.visible
      const mat = mesh.material as THREE.MeshPhongMaterial
      mat.opacity = st.opacity
      mat.transparent = st.opacity < 1
      mat.depthWrite = st.opacity > 0.9
    }
  },
  { deep: true },
)

watch(
  () => ({ ...props.crosshair }),
  () => {
    syncCrosshairToScene()
    scheduleSliceTextureRefresh()
  },
)

watch(showMri, () => {
  if (showMri.value) refreshAllSliceTextures()
  else applyNoMaps()
})

watch(
  () => props.modality,
  () => {
    invalidateSliceTextures()
    refreshAllSliceTextures()
  },
)

// ===== MRI 参考面纹理 =====
const sliceCanvasCache = new Map<string, HTMLCanvasElement>()
const sliceTextures = new Map<AxisName, THREE.CanvasTexture>()
const textureTimers: Partial<Record<AxisName, ReturnType<typeof setTimeout>>> = {}
let textureSeq = 0

function textureKey(plane: AxisName, index: number) {
  return `${plane}:${index}:${props.modality ?? 't1c'}`
}

function invalidateSliceTextures() {
  sliceCanvasCache.clear()
  textureSeq++
  for (const t of Object.values(textureTimers)) if (t) clearTimeout(t)
  applyNoMaps()
}

function applyNoMaps() {
  for (const handle of tumorGroup?.children ?? []) {
    const mat = (handle as THREE.Mesh).material as THREE.MeshBasicMaterial | undefined
    if (!(mat instanceof THREE.MeshBasicMaterial)) continue
    if (mat.map) {
      mat.map.dispose()
      mat.map = null
      mat.opacity = 0.06
      mat.needsUpdate = true
    }
  }
}

function scheduleSliceTextureRefresh() {
  if (!showMri.value || !header.value) return
  for (const axis of ['axial', 'coronal', 'sagittal'] as AxisName[]) {
    const idx = props.crosshair[axis]
    const key = textureKey(axis, idx)
    if (sliceCanvasCache.has(key)) continue
    const t = textureTimers[axis]
    if (t) clearTimeout(t)
    textureTimers[axis] = setTimeout(() => void ensureSliceTexture(axis, idx), 110)
  }
}

async function refreshAllSliceTextures() {
  if (!showMri.value || !header.value) return
  for (const axis of ['axial', 'coronal', 'sagittal'] as AxisName[]) {
    await ensureSliceTexture(axis, props.crosshair[axis])
  }
}

async function ensureSliceTexture(axis: AxisName, index: number) {
  const seq = ++textureSeq
  const key = textureKey(axis, index)
  let canvas = sliceCanvasCache.get(key)
  if (!canvas) {
    try {
      const data =
        props.source === 'case'
          ? await fetchSlice(props.caseId!, props.expId!, axis, index, props.modality ?? 't1c')
          : await getPredictionSlice(props.predictionId!, axis, index, props.modality ?? 't1c')
      if (seq !== textureSeq) return
      if (!data?.mri?.length || !data.mri[0]?.length) return // 无 MRI 数据则保持纯色参考面
      canvas = drawSliceCanvas(data.mri)
      sliceCanvasCache.set(key, canvas)
    } catch {
      return // 静默降级为纯色参考面
    }
  }
  applyMapToHandle(axis, canvas, index)
}

/** 灰度像素写入离屏画布（行序即 2D 视图显示顺序） */
function drawSliceCanvas(rows: number[][]): HTMLCanvasElement {
  const h = rows.length
  const w = rows[0]?.length ?? 0
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  const ctx = canvas.getContext('2d')!
  const img = ctx.createImageData(w, h)
  for (let y = 0; y < h; y++) {
    const rowOff = y * w * 4
    for (let x = 0; x < w; x++) {
      const i = rowOff + x * 4
      const g = rows[y]?.[x] ?? 0
      img.data[i] = g
      img.data[i + 1] = g
      img.data[i + 2] = g
      img.data[i + 3] = 255
    }
  }
  ctx.putImageData(img, 0, 0)
  return canvas
}

function applyMapToHandle(axis: AxisName, canvas: HTMLCanvasElement, index: number) {
  if (!header.value || props.crosshair[axis] !== index) return // 已滑走，过期
  const handle = tumorGroup?.children.find(
    (c) => (c as THREE.Mesh).userData?.clipAxis === axis,
  ) as THREE.Mesh | undefined
  if (!handle) return
  const mat = handle.material as THREE.MeshBasicMaterial
  const tex = new THREE.CanvasTexture(canvas)
  tex.colorSpace = THREE.SRGBColorSpace
  tex.minFilter = THREE.LinearFilter
  tex.generateMipmaps = false
  const old = sliceTextures.get(axis)
  if (old && mat.map === old) old.dispose()
  mat.map = tex
  mat.color.set(0xffffff)
  mat.opacity = 0.94
  mat.needsUpdate = true
  sliceTextures.set(axis, tex)
}

// ===== 手柄拖拽 → 回写 crosshair =====
const raycaster = new THREE.Raycaster()
let dragAxis: AxisName | null = null
const dragStartPoint = new THREE.Vector3()
let dragStartIndex = 0

function pointerNdc(e: PointerEvent): THREE.Vector2 {
  const rect = canvasRef.value!.getBoundingClientRect()
  return new THREE.Vector2(
    ((e.clientX - rect.left) / rect.width) * 2 - 1,
    -((e.clientY - rect.top) / rect.height) * 2 + 1,
  )
}

/**
 * 与拖拽起点求交：临时平面包含「移动轴方向」和「视线方向」，
 * 因此交点在该轴上的分量就是拖拽后的新位置。视线近似平行于轴时改用相机上向量。
 */
function intersectDragPlane(e: PointerEvent, out: THREE.Vector3): boolean {
  if (!camera || !dragAxis) return false
  raycaster.setFromCamera(pointerNdc(e), camera)
  const axisVec = AXIS_DIRS[dragAxis]
  let second = raycaster.ray.direction.clone().negate()
  if (Math.abs(second.dot(axisVec)) > 0.98) second.copy(camera.up)
  const normal = new THREE.Vector3().crossVectors(axisVec, second)
  if (normal.lengthSq() < 1e-8) return false
  normal.normalize()

  const plane = new THREE.Plane().setFromNormalAndCoplanarPoint(normal, dragStartPoint)
  return raycaster.ray.intersectPlane(plane, out) !== null
}

function onPointerDown(e: PointerEvent) {
  if (!canvasRef.value || emptyVolume.value || !controls) return
  raycaster.setFromCamera(pointerNdc(e), camera!)
  const hits = raycaster.intersectObjects(tumorGroup?.children ?? [], false)
  const hit = hits.find((h) => (h.object.userData as any).clipAxis)
  if (!hit) return

  dragAxis = (hit.object.userData as any).clipAxis as AxisName
  dragStartPoint.copy(hit.point)
  dragStartIndex = props.crosshair[dragAxis]
  controls.enabled = false
  canvasRef.value.setPointerCapture(e.pointerId)
}

function onPointerMove(e: PointerEvent) {
  if (!dragAxis) return
  const p = new THREE.Vector3()
  if (!intersectDragPlane(e, p)) return
  const deltaWorld = p.clone().sub(dragStartPoint)
  const axisComp =
    dragAxis === 'axial' ? deltaWorld.z : dragAxis === 'coronal' ? deltaWorld.y : deltaWorld.x
  const scale = worldScale()[{ axial: 2, coronal: 1, sagittal: 0 }[dragAxis]]

  const dims = header.value?.dims
  const maxIdx = dims
    ? dragAxis === 'axial'
      ? dims[0] - 1
      : dragAxis === 'coronal'
        ? dims[1] - 1
        : dims[2] - 1
    : 255

  const next = Math.round(Math.max(0, Math.min(maxIdx, dragStartIndex + axisComp / scale)))
  if (next === props.crosshair[dragAxis]) return
  emit('update:crosshair', { ...props.crosshair, [dragAxis]: next })
}

function onPointerUp(e: PointerEvent) {
  if (!dragAxis) return
  dragAxis = null
  if (controls) controls.enabled = true
  try {
    canvasRef.value?.releasePointerCapture(e.pointerId)
  } catch {
    /* 指针可能已释放 */
  }
}

// ===== 相机 =====
function resetCamera() {
  if (!camera || !controls || !header.value) return
  const box = new THREE.Box3()
  for (const child of tumorGroup!.children) {
    const mesh = child as THREE.Mesh
    const mat = mesh.material as THREE.Material | undefined
    // 只统计肿瘤网格（Phong 材质），跳过参考面手柄（Basic 材质）
    if (!mat || mat.type !== 'MeshPhongMaterial') continue
    mesh.geometry.computeBoundingBox()
    box.union(mesh.geometry.boundingBox!)
  }
  if (box.isEmpty()) return
  const center = box.getCenter(new THREE.Vector3())
  const radius = Math.max(box.getSize(new THREE.Vector3()).length() / 2, 10)
  controls.target.copy(center)
  const dist = (radius * 0.9) / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2))
  camera.position.set(center.x + dist * 0.62, center.y + dist * 0.45, center.z + dist * 0.66)
  camera.near = Math.max(dist / 100, 0.5)
  camera.far = dist * 20
  camera.updateProjectionMatrix()
  controls.update()
}

// ===== 生命周期 =====
onMounted(() => {
  initScene()
  if (!webglSupported.value) return
  animate()
  const canvas = canvasRef.value
  if (!canvas) return
  canvas.addEventListener('pointerdown', onPointerDown)
  canvas.addEventListener('pointermove', onPointerMove)
  canvas.addEventListener('pointerup', onPointerUp)
  // 初始挂载即加载（watch 仅监听后续变化）
  loadMesh()
})

onBeforeUnmount(() => {
  cancelAnimationFrame(frameId)
  resizeObserver?.disconnect()
  const canvas = canvasRef.value
  canvas?.removeEventListener('pointerdown', onPointerDown)
  canvas?.removeEventListener('pointermove', onPointerMove)
  canvas?.removeEventListener('pointerup', onPointerUp)
  for (const t of Object.values(textureTimers)) if (t) clearTimeout(t)
  for (const t of sliceTextures.values()) t.dispose()
  sliceTextures.clear()
  sliceCanvasCache.clear()
  clearTumorGroup()
  controls?.dispose()
  renderer?.dispose()
  renderer?.forceContextLoss?.()
  renderer = null
  scene = null
})

watch(
  () => [props.source, props.caseId, props.expId, props.predictionId],
  () => loadMesh(),
)
</script>

<style scoped>
.tumor3d-viewer {
  position: relative;
  width: 100%;
  aspect-ratio: 1;
  background: var(--paper-soft);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  overflow: hidden;
  outline: none;
  transition: border-color var(--t-fast), box-shadow var(--t-fast);
}

.tumor3d-viewer.focused {
  border-color: var(--accent);
  box-shadow: 0 0 0 1px var(--accent);
}

.tumor3d-viewer canvas {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
}

.t3d-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--sp-2);
  color: var(--ink-4);
  font-size: var(--fs-meta);
  background: var(--paper-soft);
  z-index: 5;
}

.t3d-error {
  color: var(--region-ncr);
}

.t3d-info-bar {
  position: absolute;
  top: var(--sp-2);
  left: var(--sp-2);
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: 2px var(--sp-2);
  background: rgba(26, 26, 26, 0.72);
  border-radius: var(--r-pill);
  color: #fff;
  font-size: var(--fs-micro);
  z-index: 2;
  pointer-events: none;
}

.mono {
  font-family: var(--font-mono);
  opacity: 0.85;
}

.t3d-controls {
  position: absolute;
  top: var(--sp-2);
  right: var(--sp-2);
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
  padding: var(--sp-2) var(--sp-3);
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid var(--rule);
  border-radius: var(--r-soft);
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
  z-index: 3;
}

.region-row,
.section-row {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
}

.section-row {
  cursor: pointer;
  margin-top: 2px;
}

.region-check {
  accent-color: var(--accent);
}

.region-chip {
  width: 10px;
  height: 10px;
  border-radius: 3px;
  flex: none;
}

.region-name {
  font-size: var(--fs-micro);
  color: var(--ink-2);
  min-width: 34px;
}

.region-opacity {
  width: 72px;
}

.section-text {
  font-size: var(--fs-micro);
  color: var(--ink-2);
}

.reset-btn {
  margin-top: var(--sp-1);
  padding: 3px 6px;
  font-size: var(--fs-micro);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  background: #fff;
  color: var(--ink-2);
  cursor: pointer;
}

.reset-btn:hover {
  border-color: var(--accent);
  color: var(--accent);
}

.t3d-hint {
  position: absolute;
  bottom: var(--sp-2);
  left: 50%;
  transform: translateX(-50%);
  padding: 2px var(--sp-3);
  background: rgba(26, 26, 26, 0.68);
  border-radius: var(--r-pill);
  color: #fff;
  font-size: var(--fs-micro);
  white-space: nowrap;
  pointer-events: none;
  z-index: 2;
}
</style>
