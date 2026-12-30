/**
 * 3D 表面网格 API：封装后端 LMESH 自定义二进制载荷的获取与解析
 *
 * 载荷格式（对应 backend/app/services/mesh_service.py，v2 对齐布局）：
 *   "LMESH\0\0\0"(8B) | uint32LE JSON 实际长度(4B) | JSON 补空格至 4B 对齐 | 二进制段
 *   二进制段为各结构 positions(f32×3N) / normals(f32×3N) / indices(u32×3F) 顺序拼接，
 *   字节偏移记录在 JSON 元数据的 offsets 中（相对二进制段起点）。
 */

import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

/** brain 为 MRI 强度派生的脑组织外壳（无 MRI 时后端不生成该结构）；skull 为颅骨外壳 */
export type RegionKey = 'wt' | 'tc' | 'et' | 'brain' | 'skull'

/** 与三视图滑块共享的体素坐标（axial 沿 D=上下、coronal 沿 H=前后、sagittal 沿 W=左右） */
export interface Crosshair3 {
  axial: number
  coronal: number
  sagittal: number
}

export interface MeshStructureMeta {
  key: RegionKey
  name: string
  color: string
  vertex_count: number
  index_count: number
  offsets: { positions: number; normals: number; indices: number }
  centroid: [number, number, number] | null
  bbox: [[number, number, number], [number, number, number]] | null
}

export interface MeshHeader {
  version: number
  dims: [number, number, number] // [D, H, W] = [上下, 前后, 左右]，axial/coronal/sagittal 分别沿 D/H/W
  spacing: [number, number, number]
  downsample: number
  structures: MeshStructureMeta[]
  hints: { axial: number; coronal: number; sagittal: number }
}

export interface MeshGeometryData {
  meta: MeshStructureMeta
  positions: Float32Array
  normals: Float32Array
  indices: Uint32Array
}

export interface ParsedMesh {
  header: MeshHeader
  /** 以区域 key 为索引；空区域的值为 null */
  geometries: Record<RegionKey, MeshGeometryData | null>
}

/** 获取病例预测标签的网格（病例浏览页用；默认降采样 ×2，约 1/4 面数，兼顾加载与渲染性能） */
export async function fetchCaseMesh(caseId: string, expId: string, downsample = 2): Promise<ArrayBuffer> {
  const resp = await api.get(`/cases/${caseId}/mesh`, {
    params: { exp_id: expId, downsample },
    responseType: 'arraybuffer',
  })
  return resp.data as ArrayBuffer
}

/** 获取推理结果的网格（在线推理页用，prediction_id 兼容上传任务 ID 与 demo 病例名；默认 ×2） */
export async function fetchPredictionMesh(predictionId: string, downsample = 2): Promise<ArrayBuffer> {
  const resp = await api.get(`/predict/result/${predictionId}/mesh`, {
    params: { downsample },
    responseType: 'arraybuffer',
  })
  return resp.data as ArrayBuffer
}

const DECODER = new TextDecoder('utf-8')

/** 解析 LMESH 载荷为可直接喂给 three.BufferGeometry 的数据 */
export function parseMeshPayload(buffer: ArrayBuffer): ParsedMesh {
  if (buffer.byteLength < 16 || String.fromCharCode(...new Uint8Array(buffer.slice(0, 5))) !== 'LMESH') {
    throw new Error('网格数据格式错误：魔数不符')
  }

  // 头部总长 12 字节且补齐到 4 的倍数 ⇒ 二进制段基址必然按元素对齐，
  // 可安全创建 JS 类型化数组视图（要求 byteOffset % elementSize === 0）
  const view = new DataView(buffer)
  const jsonLen = view.getUint32(8, true)
  const base = 12 + jsonLen

  const header = JSON.parse(
    DECODER.decode(new Uint8Array(buffer, 12, jsonLen)),
  ) as MeshHeader

  const f32 = new Float32Array(buffer, base)
  const u32 = new Uint32Array(buffer, base)

  const geometries: ParsedMesh['geometries'] = { wt: null, tc: null, et: null, brain: null, skull: null }
  for (const meta of header.structures) {
    if (!meta.vertex_count || !meta.index_count) continue
    const pOff = meta.offsets.positions / 4
    const nOff = meta.offsets.normals / 4
    const iOff = meta.offsets.indices / 4
    geometries[meta.key] = {
      meta,
      positions: f32.slice(pOff, pOff + meta.vertex_count * 3),
      normals: f32.slice(nOff, nOff + meta.vertex_count * 3),
      indices: u32.slice(iOff, iOff + meta.index_count * 3),
    }
  }

  return { header, geometries }
}
