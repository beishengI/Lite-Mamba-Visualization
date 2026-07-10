"""API 集成测试"""

import urllib.request
import json

BASE_URL = "http://localhost:8000"

def test(endpoint, desc):
    try:
        resp = urllib.request.urlopen(f"{BASE_URL}{endpoint}")
        data = json.loads(resp.read())
        print(f"  [OK] {desc}")
        return data
    except Exception as e:
        print(f"  [FAIL] {desc}: {e}")
        return None

def main():
    print("=" * 50)
    print("API 集成测试")
    print("=" * 50)

    # 1. 健康检查
    test("/api/health", "健康检查")

    # 2. 实验列表
    data = test("/api/experiments", "实验列表")
    if data:
        print(f"        共 {len(data)} 组实验")
        ids = [e["exp_id"] for e in data]
        print(f"        实验编号: {', '.join(ids)}")

    # 3. 按分组筛选
    test("/api/experiments?group=ablation", "消融实验分组筛选")

    # 4. 单实验详情
    test("/api/experiments/E001", "实验 E001 详情")

    # 5. 多实验对比
    test("/api/experiments/compare?ids=E001,E016", "E001 vs E016 对比")

    # 6. 消融数据
    data = test("/api/experiments/ablation", "消融实验数据")
    if data:
        print(f"        共 {len(data)} 个消融步骤")
        for d in data:
            print(f"          {d['step']} {d['label']}: ΔDice={d['delta_dice_avg']}")

    # 7. 散点图数据
    data = test("/api/experiments/scatter?x=params_m&y=dice_avg", "散点图数据")
    if data:
        print(f"        共 {len(data)} 个数据点")

    # 8. 雷达图数据
    data = test("/api/experiments/radar?ids=E001,E002,E016", "雷达图数据")
    if data:
        print(f"        共 {len(data)} 个雷达图数据")

    # 9. CSV 导出
    test("/api/export/csv?experiment_ids=E001,E002", "CSV 导出")

    # 10. LaTeX 导出
    test("/api/export/latex?experiment_ids=E001,E002", "LaTeX 导出")

    # 11. 病例列表
    test("/api/cases?split=test&page=1&page_size=5", "病例列表（测试集）")

    # 12. 分布数据
    test("/api/experiments/E016/distribution", "E016 分布数据")

    # 13. Per-case 数据
    data = test("/api/experiments/E016/per-case?limit=3", "E016 per-case 数据")
    if data:
        print(f"        共 {len(data)} 条 per-case 记录")

    print("=" * 50)
    print("API 测试完成!")
    print("=" * 50)


if __name__ == "__main__":
    main()
