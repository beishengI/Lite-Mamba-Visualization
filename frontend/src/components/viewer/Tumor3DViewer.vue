<template>
  <div
    ref="rootRef"
    class="tumor3d-viewer"
    :class="{ focused: isFocused, 'is-fullscreen': isFullscreen }"
    @mouseenter="isFocused = true"
    @mouseleave="isFocused = false"
  >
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

    <!-- 左上角信息条（网格精度按钮可点击切换：标准=更快更流畅，精细=更高面数） -->
    <div v-if="ready && !emptyVolume" class="t3d-info-bar">
      <span>3D 立体模型</span>
      <button
        type="button"
        class="t3d-quality-btn mono"
        :title="meshQuality === 'fine' ? '当前：精细网格，点击切回标准（更流畅）' : '当前：标准网格，点击切换精细（更清晰、较吃显卡）'"
        @click.stop="toggleQuality"
      >
        降采样×{{ header?.downsample ?? 2 }}
      </button>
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
          :disabled="!st.visible || st.key === 'brain'"
        />
      </div>
      <!-- 脑外壳显示模式：实体（立体感）/ 透视（观察内部肿瘤） -->
      <div v-if="hasBrain" class="section-row brain-mode-row" title="实体：完整颅形立体展示；透视：半透明观察内部肿瘤">
        <span class="section-text">脑部显示</span>
        <el-radio-group v-model="brainMode" size="small">
          <el-radio-button value="solid">实体</el-radio-button>
          <el-radio-button value="xray">透视</el-radio-button>
        </el-radio-group>
      </div>
      <label class="section-row" title="参考面叠加当前切位的 MRI 切片">
        <input v-model="showMri" type="checkbox" class="region-check" />
        <span class="section-text">MRI 参考面</span>
      </label>
      <label class="section-row" title="保留索引低侧做剖面观察">
        <input v-model="sectionEnabled" type="checkbox" class="region-check" />
        <span class="section-text">沿参考面剖开</span>
      </label>
      <div class="controls-actions">
        <button class="reset-btn" type="button" title="回到默认视角" @click.stop="resetCamera">
          <el-icon :size="12"><Aim /></el-icon>
          <span>重置视角</span>
        </button>
        <button
          class="reset-btn"
          type="button"
          :title="isFullscreen ? '退出全屏 (Esc)' : '全屏查看 3D 模型'"
          @click.stop="toggleFullscreen"
        >
          <el-icon :size="12"><FullScreen /></el-icon>
          <span>{{ isFullscreen ? '退出全屏' : '全屏' }}</span>
        </button>
      </div>
    </div>

    <div v-if="ready && !emptyVolume && isFocused" class="t3d-hint">
      拖拽彩色平面裁剪，与三视图滑块双向联动
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, shallowRef, watch } from 'vue'
import { Aim, FullScreen, InfoFilled, Loading, WarningFilled } from '@element-plus/icons-vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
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
const rootRef = ref<HTMLDivElement | null>(null)
const canvasRef = ref<HTMLCanvasElement | null>(null)
const loading = ref(false)
const error = ref('')
const isFocused = ref(false)
const webglSupported = ref(true)
const emptyVolume = ref(false)
const header = shallowRef<MeshHeader | null>(null)
const ready = computed(() => !!header.value && !loading.value && !error.value)
const progressText = ref('正在生成 3D 网格...')
/** 全屏状态（Fullscreen API on 根元素；退出有 fullscreenchange 事件兜底） */
const isFullscreen = ref(false)
/**
 * 网格精度：standard=降采样×2（约 5.8 万顶点，加载 ~2s、渲染轻，默认）；
 * fine=降采样×1（约 33.5 万顶点，更细腻但更吃显卡，可在信息条切换）。
 * 之前默认 ×1 导致低配显卡明显掉帧，性能与画质改为用户可选。
 */
const meshQuality = ref<'standard' | 'fine'>('standard')
function downsampleOf(q: 'standard' | 'fine'): number {
  return q === 'fine' ? 1 : 2
}
// MRI 参考面默认关闭：带纹理的参考面近乎不透明，会像刀面一样把立体模型
// “切开”遮挡一半（视觉上误以为模型缺失）；需要时手动勾选叠加。
const showMri = ref(false)
const sectionEnabled = ref(false)

/** 脑外壳显示模式：实体（不透明立体）/ 透视（半透明看内部肿瘤）。
 *  默认透视：避免不透明白壳挡住颅骨轮廓与内部肿瘤，打开 3D 即见完整颅骨。
 *  注意：颅顶曲面与默认俯视视角近似掠射角，半透明叠加下极易淡出视线，
 *  被误读为"只有颅底"；透视透明度不宜过低（0.28→0.5），保住颅顶存在感 */
type BrainMode = 'solid' | 'xray'
const brainMode = ref<BrainMode>('xray')
const BRAIN_OPACITY: Record<BrainMode, number> = { solid: 1, xray: 0.5 }
const hasBrain = computed(() => structures.some((s) => s.key === 'brain'))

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
let intersectionObserver: IntersectionObserver | null = null
let frameId = 0
let loadSeq = 0

// ===== 按需渲染状态 =====
// 旧实现每帧无条件 render：静止时也以 60fps 全屏重绘（PBR+透明双面+多光照），
// 集成显卡上 GPU 持续满载导致页面整体卡顿（连 2D 切片翻页都拖慢）。
// 现在只有相机变化（OrbitControls change 事件）、网格/材质/尺寸变更时才渲染一帧。
let needsRender = false
/** 组件可见且页面在前台时才跑渲染循环 */
let active = false
let inViewport = true

function requestRender() {
  needsRender = true
  if (active) startLoop()
}

function startLoop() {
  if (frameId || !active) return
  frameId = requestAnimationFrame(loop)
}

function stopLoop() {
  if (frameId) {
    cancelAnimationFrame(frameId)
    frameId = 0
  }
}

function loop() {
  if (!active || !renderer || !scene || !camera) {
    frameId = 0
    return
  }
  const hadPending = needsRender
  // update() 开销很小：仅做相机数学更新；只有相机真的变化时才派发 change → needsRender
  controls?.update()
  if (needsRender) {
    needsRender = false
    renderer.render(scene, camera)
  }
  // 本帧有渲染或有新变化（含阻尼惯性）才继续下一帧；静止后自动停循环，GPU 空闲
  if (needsRender || hadPending) {
    frameId = requestAnimationFrame(loop)
  } else {
    frameId = 0
  }
}

function setActive(v: boolean) {
  if (active === v) return
  active = v
  if (v) {
    requestRender()
  } else {
    stopLoop()
  }
}

function onVisibilityChange() {
  setActive(!document.hidden && inViewport)
}

// 裁剪平面固定三枚（世界坐标系，几何体不整体平移），材质只引用同一数组实例。
// 法向取负轴方向：保留 signed distance = n·p + c ≥ 0，即保留索引 ≤ crosshair 的低侧。
// 世界轴映射：X=左右(sagittal)、Y=上下(axial)、Z=前后(coronal)，真实"上"对齐场景 Y
const clipPlanes = [
  new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e6), // axial：保留 y ≤ 边界（水平切面）
  new THREE.Plane(new THREE.Vector3(0, 0, -1), 1e6), // coronal：保留 z ≤ 边界（冠状垂直切）
  new THREE.Plane(new THREE.Vector3(-1, 0, 0), 1e6), // sagittal：保留 x ≤ 边界（矢状垂直切）
]

const AXIS_DIRS: Record<AxisName, THREE.Vector3> = {
  axial: new THREE.Vector3(0, 1, 0), // 上下 = 世界 Y
  coronal: new THREE.Vector3(0, 0, 1), // 前后 = 世界 Z
  sagittal: new THREE.Vector3(1, 0, 0), // 左右 = 世界 X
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
    renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true,
      powerPreference: 'high-performance',
      stencil: false,
    })
  } catch {
    webglSupported.value = false
    return
  }
  renderer.localClippingEnabled = true
  // 电影级色调映射 + sRGB 输出：让组织材质有体积感和真实高光
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.toneMapping = THREE.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.05
  // 限制 DPR 上限 1.5：2 时像素量是 1.5 的 1.78 倍，对 PBR 透明叠层代价过高
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5))

  scene = new THREE.Scene()
  // 柔和工作室径向渐变背景，替代死板的纯色底
  try {
    const bg = document.createElement('canvas')
    bg.width = bg.height = 512
    const ctx = bg.getContext('2d')
    if (ctx) {
      const grad = ctx.createRadialGradient(256, 210, 30, 256, 256, 390)
      grad.addColorStop(0, '#fcfbf8')
      grad.addColorStop(0.62, '#f1eee7')
      grad.addColorStop(1, '#e2ded4')
      ctx.fillStyle = grad
      ctx.fillRect(0, 0, 512, 512)
      const bgTex = new THREE.CanvasTexture(bg)
      bgTex.colorSpace = THREE.SRGBColorSpace
      scene.background = bgTex
    } else {
      scene.background = new THREE.Color(0xf4f1ea)
    }
  } catch {
    scene.background = new THREE.Color(0xf4f1ea)
  }

  // 柔光箱环境反射：PBR 材质的高光与暗部层次主要来自这里
  try {
    const pmrem = new THREE.PMREMGenerator(renderer)
    scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture
    pmrem.dispose()
  } catch {
    /* 环境贴图失败时保留基础光照 */
  }

  camera = new THREE.PerspectiveCamera(42, 1, 1, 4000)
  camera.position.set(260, 200, 320)

  controls = new OrbitControls(camera, canvas)
  controls.enableDamping = true
  controls.dampingFactor = 0.08
  controls.maxDistance = 1500
  // 相机被用户操作/阻尼惯性改变时，调度一帧渲染
  controls.addEventListener('change', requestRender)

  // 三点布光：暖主光 + 冷补光 + 轮廓光，避免模型像灰泥块
  scene.add(new THREE.HemisphereLight(0xfff8ee, 0x6f7d7a, 0.55))
  const key = new THREE.DirectionalLight(0xfff3e2, 2.2)
  key.position.set(340, 460, 300)
  scene.add(key)
  const fill = new THREE.DirectionalLight(0xcfe0ff, 0.8)
  fill.position.set(-360, 120, 240)
  scene.add(fill)
  const rim = new THREE.DirectionalLight(0xffffff, 1.15)
  rim.position.set(-220, 280, -380)
  scene.add(rim)

  tumorGroup = new THREE.Group()
  scene.add(tumorGroup)

  resizeObserver = new ResizeObserver(() => {
    resize()
    requestRender()
  })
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

// ===== 数据加载与网格构建 =====
async function loadMesh() {
  const seq = ++loadSeq
  if (props.source === 'case' && (!props.caseId || !props.expId)) return
  if (props.source === 'prediction' && !props.predictionId) return

  const firstLoad = structures.length === 0
  error.value = ''
  emptyVolume.value = false
  loading.value = true
  progressText.value = firstLoad
    ? meshQuality.value === 'fine'
      ? '后端正在提取精细表面（首次约 8 秒）...'
      : '后端正在提取 3D 表面（首次约 2 秒）...'
    : '正在切换网格精度...'
  invalidateSliceTextures()

  try {
    const ds = downsampleOf(meshQuality.value)
    const buffer =
      props.source === 'case'
        ? await fetchCaseMesh(props.caseId!, props.expId!, ds)
        : await fetchPredictionMesh(props.predictionId!, ds)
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

/** 是否被外层实体遮蔽：颅骨外壳(可见且不透明)或脑壳(实体+可见)都会包住肿瘤。
 *  此时关闭肿瘤材质的深度测试让其“穿透”外壳可见，避免误以为病灶缺失 */
function brainSolidCovering(): boolean {
  const skull = structures.find((s) => s.key === 'skull')
  if (skull && skull.visible && skull.opacity >= 0.99) return true
  const brain = structures.find((s) => s.key === 'brain')
  return !!brain && brain.visible && brainMode.value === 'solid'
}

function applyTumorDepthTest() {
  if (!tumorGroup) return
  const solid = brainSolidCovering()
  for (const child of tumorGroup.children) {
    const mesh = child as THREE.Mesh
    const key =
      mesh.material instanceof THREE.MeshStandardMaterial
        ? ((mesh.material as any).userData?.structureKey as RegionKey | undefined)
        : undefined
    if (!key || key === 'brain' || key === 'skull') continue
    ;(mesh.material as THREE.MeshStandardMaterial).depthTest = !solid
  }
}

/** 用多频正弦噪声 + 法线朝向给脑表面生成顶点色：模拟脑回明暗与组织斑驳，避免“灰泥块”观感 */
function buildBrainVertexColors(positions: Float32Array, normals: Float32Array): Float32Array {
  const count = positions.length / 3
  const out = new Float32Array(count * 3)
  const cDeep = new THREE.Color(0xb69b92)
  const cMid = new THREE.Color(0xd9c2b9)
  const cLight = new THREE.Color(0xf2e5de)
  const tmp = new THREE.Color()
  for (let i = 0; i < count; i++) {
    const x = positions[i * 3]
    const y = positions[i * 3 + 1]
    const z = positions[i * 3 + 2]
    const n1 = Math.sin(x * 0.052 + Math.sin(y * 0.041) * 1.7) * Math.cos(z * 0.047 + y * 0.013)
    const n2 = Math.sin(x * 0.13 + z * 0.11) * Math.sin(y * 0.15 + 1.3)
    const up = (normals[i * 3 + 1] || 0) * 0.5 + 0.5
    let t = 0.5 + n1 * 0.26 + n2 * 0.12 + (up - 0.5) * 0.28
    t = Math.max(0, Math.min(1, t))
    if (t < 0.5) tmp.copy(cDeep).lerp(cMid, t * 2)
    else tmp.copy(cMid).lerp(cLight, (t - 0.5) * 2)
    out[i * 3] = tmp.r
    out[i * 3 + 1] = tmp.g
    out[i * 3 + 2] = tmp.b
  }
  return out
}

function rebuild(parsed: ReturnType<typeof parseMeshPayload>) {
  clearTumorGroup()

  const previous = new Map(structures.map((s) => [s.key, s]))
  structures.length = 0
  for (const meta of parsed.header.structures) {
    // 空脑结构（无 MRI）不入控制列表，避免多余行；肿瘤区域空结构保留原逻辑（隐藏占位）
    if (meta.key === 'brain' && !meta.vertex_count) continue
    if (meta.key === 'skull' && !meta.vertex_count) continue
    const old = previous.get(meta.key)
    structures.push({
      key: meta.key,
      name: meta.name,
      color: meta.color,
      // 颅骨外壳默认高不透明度骨色（0.85）：俯视掠射角下颅顶曲面容易淡出，
      // 低透明度会被误读为"只有颅底"；用户可自行调低/隐藏；脑壳经 brainMode 接管
      visible: old ? old.visible : true,
      opacity: old
        ? old.opacity
        : meta.key === 'wt'
          ? 0.26
          : meta.key === 'tc'
            ? 0.5
            : meta.key === 'et'
              ? 0.96
              : meta.key === 'skull'
                ? 0.5
                : BRAIN_OPACITY[brainMode.value],
    })
  }

  let hasContent = false
  for (const key of ['skull', 'brain', 'wt', 'tc', 'et'] as RegionKey[]) {
    const geo = parsed.geometries[key]
    if (!geo) continue
    hasContent = true
    const st = structures.find((s) => s.key === key)
    if (!st) continue

    const geometry = new THREE.BufferGeometry()
    geometry.setAttribute('position', new THREE.BufferAttribute(geo.positions, 3))
    geometry.setAttribute('normal', new THREE.BufferAttribute(geo.normals, 3))
    // 索引属性必须 itemSize=1：Three 直接把 index.count 当作 drawElements 的索引数，
    // 传 3 会让 count 缩为实际索引数的 1/3，只绘制前 1/3 三角形（模型大面积缺失）
    geometry.setIndex(new THREE.BufferAttribute(geo.indices, 1))

    const isBrain = key === 'brain'
    const isSkull = key === 'skull'
    const isTumor = !isBrain && !isSkull

    if (isBrain) {
      geometry.setAttribute(
        'color',
        new THREE.BufferAttribute(buildBrainVertexColors(geo.positions, geo.normals), 3),
      )
    }

    // 材质从 MeshPhysicalMaterial（clearcoat/sheen）换为 MeshStandardMaterial：
    // 物理清漆与绒面 shader 在集成显卡上开销显著，而 300~640px 画布几乎看不出差别；
    // 环境反射 + 顶点色 + 三点布光仍保留层次感
    const material = new THREE.MeshStandardMaterial({
      color: isBrain ? 0xffffff : isSkull ? 0xe9dfcf : st.color,
      vertexColors: isBrain,
      roughness: isBrain ? 0.6 : isSkull ? 0.8 : 0.36,
      metalness: 0.0,
      envMapIntensity: isBrain ? 0.55 : isSkull ? 0.65 : 0.72,
      emissive: isTumor ? new THREE.Color(st.color).multiplyScalar(0.12) : new THREE.Color(0x000000),
      emissiveIntensity: isTumor ? 0.45 : 0,
      side: THREE.DoubleSide,
      transparent: isSkull ? st.opacity < 1 : isBrain ? brainMode.value === 'xray' : st.opacity < 1,
      opacity: isSkull ? st.opacity : isBrain ? BRAIN_OPACITY[brainMode.value] : st.opacity,
      depthWrite: isSkull ? false : isBrain ? brainMode.value === 'solid' : key === 'et',
      clippingPlanes: clipPlanes,
    })
    material.userData.structureKey = key

    const mesh = new THREE.Mesh(geometry, material)
    // 绘序：颅骨外壳最外层(先画，作背景)，脑外壳次之，肿瘤按 wt(外层)→tc→et(内核)
    // 依次后绘——ET 是最内层，若先绘会被半透明 TC/WT 盖成暗色，视觉上误以为缺失；
    // 无脑/颅骨时保持原有相对顺序（整体偏移不影响排序语义）
    mesh.renderOrder = isSkull ? -2 : isBrain ? -1 : key === 'wt' ? 0 : key === 'tc' ? 1 : 2
    tumorGroup!.add(mesh)
  }

  applyTumorDepthTest()

  if (!hasContent) {
    emptyVolume.value = true
    return
  }

  buildClipHandles()
  syncCrosshairToScene()
  resetCamera()
  requestRender()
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
 * 三平面的世界角点定义。世界轴 X=左右(W)、Y=上下(D)、Z=前后(H)；
 * 纹理顶边(v=1)对应后端切片行 0，与 2D 视图显示行序一致：
 * - axial(⊥Y)：u 沿 X(W)=切片列，v 沿 Z(H)=切片行
 * - coronal(⊥Z)：u 沿 X(W)=列，v 沿 Y(D)=行
 * - sagittal(⊥X)：u 沿 Z(H)=列，v 沿 Y(D)=行
 */
function planeCorners(axis: AxisName, ch: Crosshair3): [THREE.Vector3, THREE.Vector3, THREE.Vector3] {
  const scale = worldScale()
  const [D, H, W] = header.value?.dims ?? [256, 256, 256]
  const sx = W * scale[0] // 世界 X = 左右
  const sy = D * scale[1] // 世界 Y = 上下
  const sz = H * scale[2] // 世界 Z = 前后
  if (axis === 'axial') {
    const yc = (ch.axial + 0.5) * scale[1]
    return [
      new THREE.Vector3(0, yc, sz),
      new THREE.Vector3(sx, yc, sz),
      new THREE.Vector3(0, yc, 0),
    ]
  }
  if (axis === 'coronal') {
    const zc = (ch.coronal + 0.5) * scale[2]
    return [
      new THREE.Vector3(0, sy, zc),
      new THREE.Vector3(sx, sy, zc),
      new THREE.Vector3(0, 0, zc),
    ]
  }
  const xc = (ch.sagittal + 0.5) * scale[0]
  return [
    new THREE.Vector3(xc, sy, 0),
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
      opacity: showMri.value ? 0.055 : 0.035,
      side: THREE.DoubleSide,
      depthWrite: false,
    })
    const handle = new THREE.Mesh(geo, mat)
    handle.userData.clipAxis = axis
    // 彩色边框增强可视性（子节点随几何重建一起刷新）；降低存在感，避免抢主体
    handle.add(
      new THREE.LineSegments(
        new THREE.EdgesGeometry(geo),
        new THREE.LineBasicMaterial({ color: HANDLE_COLOR[axis], transparent: true, opacity: 0.28 }),
      ),
    )
    tumorGroup!.add(handle)
  }
  syncCrosshairToScene()
  refreshAllSliceTextures()
}

/** 体素索引 → 世界坐标的每轴缩放（世界 X/Y/Z = W/D/H = 左右/上下/前后） */
function worldScale(): [number, number, number] {
  const s = header.value?.spacing ?? [1, 1, 1]
  return [s[2], s[0], s[1]]
}

/** 把页面级 crosshair 同步到裁剪平面常量并用绝对角点重建参考面几何 */
function syncCrosshairToScene() {
  const scale = worldScale()
  const ch = props.crosshair

  if (!sectionEnabled.value) {
    for (const p of clipPlanes) p.constant = 1e6
  } else {
    clipPlanes[0].constant = (ch.axial + 0.5) * scale[1]
    clipPlanes[1].constant = (ch.coronal + 0.5) * scale[2]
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
        new THREE.LineBasicMaterial({ color: HANDLE_COLOR[axis], transparent: true, opacity: 0.28 }),
      ),
    )
  }
}

// 结构显隐/透明度 → 材质属性联动（脑外壳透明度由 brainMode 接管，不受滑块影响）
watch(
  structures,
  () => {
    if (!tumorGroup) return
    for (const child of tumorGroup.children) {
      const mesh = child as THREE.Mesh
      const key =
        mesh.material instanceof THREE.MeshStandardMaterial
          ? ((mesh.material as any).userData?.structureKey as RegionKey | undefined)
          : undefined
      if (!key) continue
      const st = structures.find((s) => s.key === key)
      if (!st) continue
      mesh.visible = st.visible
      const mat = mesh.material as THREE.MeshStandardMaterial
      if (key === 'brain') {
        mat.opacity = BRAIN_OPACITY[brainMode.value]
        mat.transparent = brainMode.value === 'xray'
        mat.depthWrite = brainMode.value === 'solid'
      } else if (key === 'skull') {
        // 颅骨外壳保持半透明，不写深度，避免遮挡内部脑/肿瘤的透明排序
        mat.opacity = st.opacity
        mat.transparent = st.opacity < 1
        mat.depthWrite = false
      } else {
        mat.opacity = st.opacity
        mat.transparent = st.opacity < 1
        mat.depthWrite = st.opacity > 0.9
      }
    }
    // 脑壳显隐变化会改变肿瘤是否被遮挡，同步肿瘤深度测试策略；
    // 同时保障颅骨/脑壳不被视锥裁剪
    applyTumorDepthTest()
    ensureCameraFits()
    requestRender()
  },
  { deep: true },
)

// 脑部显示模式切换：同步 structures 状态（滑块显示值）并触发材质刷新，随后重绘保证透明排序正确
watch(brainMode, () => {
  const st = structures.find((s) => s.key === 'brain')
  if (st) st.opacity = BRAIN_OPACITY[brainMode.value]
  applyTumorDepthTest()
  ensureCameraFits()
  requestRender()
})

watch(
  () => ({ ...props.crosshair }),
  () => {
    syncCrosshairToScene()
    scheduleSliceTextureRefresh()
    requestRender()
  },
)

// 剖开开关必须立即同步：否则取消勾选后裁剪平面常量不复位，
// 模型会保持被切掉的状态，视觉上误以为“模型不完整”
watch(sectionEnabled, () => {
  syncCrosshairToScene()
  requestRender()
})

watch(showMri, () => {
  if (showMri.value) refreshAllSliceTextures()
  else applyNoMaps()
  requestRender()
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
      mat.opacity = 0.035
      mat.needsUpdate = true
    }
  }
  requestRender()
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
  mat.opacity = 0.82
  mat.needsUpdate = true
  sliceTextures.set(axis, tex)
  requestRender()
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
    dragAxis === 'axial' ? deltaWorld.y : dragAxis === 'coronal' ? deltaWorld.z : deltaWorld.x
  const scale = worldScale()[{ axial: 1, coronal: 2, sagittal: 0 }[dragAxis]]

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
/** 计算所有可见实体（Phong 材质）网格的包围盒；颅骨/脑壳/肿瘤均计入，保证框全外壳 */
function visibleBox(): THREE.Box3 {
  const box = new THREE.Box3()
  for (const child of tumorGroup?.children ?? []) {
    const mesh = child as THREE.Mesh
    const mat = mesh.material as THREE.Material | undefined
    // 只统计可见的实体网格（Phong 材质），跳过参考面手柄（Basic 材质）
    if (!mat || !(mesh.material instanceof THREE.MeshStandardMaterial)) continue
    if (!mesh.visible) continue
    mesh.geometry.computeBoundingBox()
    box.union(mesh.geometry.boundingBox!)
  }
  return box
}

/** 框住当前可见外壳并重置视角：首次加载与"重置视角"按钮用 */
function resetCamera() {
  if (!camera || !controls || !header.value) return
  const box = visibleBox()
  if (box.isEmpty()) return
  const center = box.getCenter(new THREE.Vector3())
  const radius = Math.max(box.getSize(new THREE.Vector3()).length() / 2, 10)
  controls.target.copy(center)
  // 系数 1.25：留出边距，兼容非正方形画布（fov 为垂直视角，宽画布安全）
  const dist = (radius * 1.25) / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2))
  // 俯仰角压低（约 20°）：过高俯角下颅顶曲面近似掠射角、淡出成"椭圆环"，
  // 容易被误读为"只有颅底"；侧偏视角让头颅立体轮廓与颅顶都清晰可辨
  camera.position.set(center.x + dist * 0.72, center.y + dist * 0.26, center.z + dist * 0.64)
  camera.near = Math.max(dist / 100, 0.5)
  camera.far = dist * 20
  camera.updateProjectionMatrix()
  controls.update()
}

/** 结构显隐/脑壳模式变化后调用：确保可见外壳不被 far/near 视锥裁剪，不改用户朝向与位置 */
function ensureCameraFits() {
  if (!camera || !header.value) return
  const box = visibleBox()
  if (box.isEmpty()) return
  const radius = Math.max(box.getSize(new THREE.Vector3()).length() / 2, 10)
  camera.far = Math.max(camera.far, radius * 20)
  camera.near = Math.min(camera.near, Math.max(radius / 100, 0.5))
  camera.updateProjectionMatrix()
}

// ===== 全屏（Fullscreen API，作用于组件根元素）=====
async function toggleFullscreen() {
  const el = rootRef.value
  if (!el) return
  try {
    if (document.fullscreenElement === el) {
      await document.exitFullscreen()
    } else {
      await el.requestFullscreen()
    }
  } catch {
    /* 浏览器/浏览器策略拒绝全屏时静默，不影响常规使用 */
  }
}

function onFullscreenChange() {
  isFullscreen.value = document.fullscreenElement === rootRef.value
  // 进入/退出全屏后容器尺寸变化（ResizeObserver 也会兜底），重置一次视口比例并重绘
  resize()
  requestRender()
}

// ===== 网格精度切换（标准 ×2 ↔ 精细 ×1）=====
function toggleQuality() {
  if (loading.value) return
  meshQuality.value = meshQuality.value === 'fine' ? 'standard' : 'fine'
  loadMesh()
}

// ===== 生命周期 =====
onMounted(() => {
  initScene()
  if (!webglSupported.value) return
  document.addEventListener('fullscreenchange', onFullscreenChange)
  document.addEventListener('visibilitychange', onVisibilityChange)
  // 元素在视口内才渲染：3D 面板滚出 main-area 滚动区时暂停循环，避免无谓占用 GPU
  if (typeof IntersectionObserver !== 'undefined' && rootRef.value) {
    intersectionObserver = new IntersectionObserver(
      (entries) => {
        const entry = entries[entries.length - 1]
        inViewport = entry ? entry.isIntersecting : true
        onVisibilityChange()
      },
      { rootMargin: '80px' },
    )
    intersectionObserver.observe(rootRef.value)
  }
  inViewport = true
  // 可见性与页面前后台共同决定循环开关
  setActive(!document.hidden && inViewport)
  const canvas = canvasRef.value
  if (!canvas) return
  canvas.addEventListener('pointerdown', onPointerDown)
  canvas.addEventListener('pointermove', onPointerMove)
  canvas.addEventListener('pointerup', onPointerUp)
  // 初始挂载即加载（watch 仅监听后续变化）
  loadMesh()
})

onBeforeUnmount(() => {
  stopLoop()
  resizeObserver?.disconnect()
  intersectionObserver?.disconnect()
  document.removeEventListener('fullscreenchange', onFullscreenChange)
  document.removeEventListener('visibilitychange', onVisibilityChange)
  controls?.removeEventListener('change', requestRender)
  const canvas = canvasRef.value
  canvas?.removeEventListener('pointerdown', onPointerDown)
  canvas?.removeEventListener('pointermove', onPointerMove)
  canvas?.removeEventListener('pointerup', onPointerUp)
  for (const t of Object.values(textureTimers)) if (t) clearTimeout(t)
  for (const t of sliceTextures.values()) t.dispose()
  sliceTextures.clear()
  sliceCanvasCache.clear()
  if (document.fullscreenElement === rootRef.value) {
    void document.exitFullscreen?.().catch(() => {})
  }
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

/* 全屏：脱离页面高度约束，铺满整个屏幕；控件与提示按全屏画布重新布局 */
.tumor3d-viewer:fullscreen,
.tumor3d-viewer.is-fullscreen {
  position: fixed;
  inset: 0;
  width: 100vw;
  height: 100vh;
  aspect-ratio: auto;
  border: none;
  border-radius: 0;
  background: #f4f1ea;
  z-index: 9999;
}

.tumor3d-viewer:fullscreen .t3d-controls,
.tumor3d-viewer.is-fullscreen .t3d-controls {
  top: 16px;
  right: 16px;
  gap: 6px;
  padding: 12px 14px;
}

.tumor3d-viewer:fullscreen .t3d-info-bar,
.tumor3d-viewer.is-fullscreen .t3d-info-bar {
  top: 16px;
  left: 16px;
}

.tumor3d-viewer:fullscreen .t3d-hint,
.tumor3d-viewer.is-fullscreen .t3d-hint {
  bottom: 18px;
  font-size: 13px;
  padding: 5px 16px;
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

/* 网格精度切换按钮（嵌在信息条内，信息条本身不接收指针事件） */
.t3d-quality-btn {
  pointer-events: auto;
  cursor: pointer;
  padding: 0 6px;
  border: 1px solid rgba(255, 255, 255, 0.35);
  border-radius: var(--r-pill);
  background: transparent;
  color: inherit;
  font-size: var(--fs-micro);
  line-height: 1.5;
}

.t3d-quality-btn:hover {
  background: rgba(255, 255, 255, 0.16);
  border-color: rgba(255, 255, 255, 0.7);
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

.brain-mode-row {
  cursor: default;
  justify-content: space-between;
  gap: var(--sp-3);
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

.controls-actions {
  display: flex;
  gap: var(--sp-1);
  margin-top: var(--sp-1);
}

.reset-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  font-size: var(--fs-micro);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  background: #fff;
  color: var(--ink-2);
  cursor: pointer;
  white-space: nowrap;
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
