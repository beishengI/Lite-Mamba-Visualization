"""3D 网格 API 冒烟测试（需后端已启动，项目根目录执行：python scripts/test_mesh_api.py）"""

import json
import struct
import urllib.request

BASE_URL = "http://localhost:8200"
MAGIC = b"LMESH"


def fetch(endpoint):
    try:
        resp = urllib.request.urlopen(f"{BASE_URL}{endpoint}")
        return resp.read()
    except Exception as e:
        print(f"  [FAIL] 请求失败 {endpoint}: {e}")
        return None


def parse(payload: bytes):
    if payload[:5] != MAGIC:
        raise ValueError(f"魔数不符: {payload[:5]!r}")
    (json_len,) = struct.unpack_from("<I", payload, 8)
    meta = json.loads(payload[12 : 12 + json_len].decode("utf-8"))
    binary_start = 12 + json_len
    return meta, len(payload) - binary_start


def verify_case_mesh():
    """校验 /api/cases/{id}/mesh 载荷结构与各结构数据完整性"""
    # 取一个有 per-case 预测的实验病例
    exps = None
    try:
        with urllib.request.urlopen(f"{BASE_URL}/api/experiments") as r:
            exps = json.loads(r.read())
    except Exception as e:
        print(f"  [FAIL] 无法获取实验列表: {e}")
        return
    exp_id = next((e["exp_id"] for e in exps), "E016")

    cases = None
    try:
        with urllib.request.urlopen(f"{BASE_URL}/api/cases?split=test&page=1&page_size=1") as r:
            cases = json.loads(r.read())
    except Exception as e:
        print(f"  [FAIL] 无法获取病例列表: {e}")
        return
    items = cases.get("items", [])
    if not items:
        print("  [FAIL] 无测试集病例")
        return
    case_id = items[0]["case_id"]

    payload = fetch(f"/api/cases/{case_id}/mesh?exp_id={exp_id}")
    if not payload:
        return

    try:
        meta, binary_len = parse(payload)
    except ValueError as e:
        print(f"  [FAIL] {e}")
        return

    print(f"  [OK] 病例网格 case={case_id} exp={exp_id} 总载荷 {len(payload) / 1024:.0f}KB")
    print(f"        dims(D,H,W)={meta['dims']} spacing={meta['spacing']} hints={meta['hints']}")
    ok = True
    used_bytes = 0
    for s in meta["structures"]:
        name = s["key"]
        if s["vertex_count"] == 0:
            print(f"        [{name}] 空（该病例无此区域）")
            continue
        pos_end = s["offsets"]["positions"] + s["vertex_count"] * 12
        nrm_end = s["offsets"]["normals"] + s["vertex_count"] * 12
        idx_end = s["offsets"]["indices"] + s["index_count"] * 12
        if idx_end > binary_len:
            print(f"  [FAIL] [{name}] 二进制段越界 {idx_end}>{binary_len}")
            ok = False
            continue
        used_bytes += idx_end - s["offsets"]["positions"]
        density = s["vertex_count"]
        bbox_span = [round(b - a, 1) for a, b in zip(s["bbox"][0], s["bbox"][1])]
        print(
            f"        [{name}] 顶点{density} 三角{s['index_count']} "
            f"bbox尺寸{bbox_span}mm 颜色{s['color']}"
        )
    leftovers = binary_len - used_bytes
    if leftovers > 4096 * 16:
        print(f"  [WARN] 未被引用的二进制字节较多: {leftovers}")
    print("  [PASS]" if ok else "  [FAIL]")


def main():
    print("=" * 50)
    print("3D 网格 API 冒烟测试")
    print("=" * 50)

    test_health()
    verify_case_mesh()

    # 推理页端点用 demo 病例验证（若可用）
    demo = None
    try:
        with urllib.request.urlopen(f"{BASE_URL}/api/predict/demo-cases?page_size=1") as r:
            demo = json.loads(r.read())
    except Exception as e:
        print(f"  [WARN] demo-cases 不可用: {e}")
    if demo and demo.get("items"):
        pid = demo["items"][0]
        name = pid.get("case_id") or pid.get("filename") or str(pid)
        payload = fetch(f"/api/predict/result/{name}/mesh")
        if payload:
            try:
                meta, _ = parse(payload)
                nonempty = [s["key"] for s in meta["structures"] if s["vertex_count"]]
                print(f"  [OK] 推理网格 prediction={name} 非空区域: {nonempty or '无'}")
            except ValueError as e:
                print(f"  [FAIL] {e}")

    print("=" * 50)
    print("3D 网格 API 测试完成!")
    print("=" * 50)


def test_health():
    try:
        with urllib.request.urlopen(f"{BASE_URL}/api/health") as r:
            data = json.loads(r.read())
        print(f"  [OK] 健康检查 version={data.get('version')}")
    except Exception as e:
        print(f"  [FAIL] 后端未启动? {e}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
