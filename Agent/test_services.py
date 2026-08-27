"""
测试 OpenAI 兼容 API
"""
import requests
import time
import json

# 基础 URL
LLM_BASE_URL = "http://localhost:8000"
EMB_BASE_URL = "http://localhost:8001"

print("=" * 60)
print("服务测试")
print("=" * 60)

# 测试 1: 健康检查
print("\n[1/4] 测试健康检查...")
try:
    llm_health = requests.get(f"{LLM_BASE_URL}/health", timeout=5).json()
    emb_health = requests.get(f"{EMB_BASE_URL}/health", timeout=5).json()
    
    print(f"  ✓ LLM 服务: {llm_health['status']}")
    print(f"  ✓ Embedding 服务: {emb_health['status']}")
    print(f"  ✓ LLM 模型: {llm_health.get('model', 'N/A')}")
    print(f"  ✓ Embedding 模型: {emb_health.get('model', 'N/A')}")
except Exception as e:
    print(f"  ✗ 失败: {e}")

# 测试 2: 文本对话
print("\n[2/4] 测试文本对话...")
try:
    start_time = time.time()
    
    response = requests.post(
        f"{LLM_BASE_URL}/v1/chat/completions",
        json={
            "model": "qwen3-vl-32b",
            "messages": [
                {"role": "user", "content": "你好，请用一句话介绍你自己。"}
            ],
            "max_tokens": 100,
            "temperature": 0.7
        },
        timeout=120
    ).json()
    
    duration = time.time() - start_time
    
    if 'choices' in response:
        result = response['choices'][0]['message']['content']
        usage = response['usage']
        
        print(f"  ✓ 响应时间: {duration:.2f} 秒")
        print(f"  ✓ 回复: {result}")
        print(f"  ✓ Token 使用: {usage['prompt_tokens']} (prompt) + {usage['completion_tokens']} (completion)")
    else:
        print(f"  ✗ 响应格式错误: {response}")
except Exception as e:
    print(f"  ✗ 失败: {e}")

# 测试 3: 图像对话
print("\n[3/4] 测试图像对话...")
try:
    # 读取图片并转换为 base64
    import base64
    with open('/home/zhangdd/qwen3vl_project/test_images/cat.jpg', 'rb') as f:
        image_base64 = base64.b64encode(f.read()).decode('utf-8')
    
    start_time = time.time()
    
    response = requests.post(
        f"{LLM_BASE_URL}/v1/chat/completions",
        json={
            "model": "qwen3-vl-32b",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "image_url": f"data:image/jpeg;base64,{image_base64}"
                        },
                        {
                            "type": "text",
                            "text": "请用中文描述这张图片中的内容。"
                        }
                    ]
                }
            ],
            "max_tokens": 150,
            "temperature": 0.7
        },
        timeout=120
    ).json()
    
    duration = time.time() - start_time
    
    if 'choices' in response:
        result = response['choices'][0]['message']['content']
        print(f"  ✓ 响应时间: {duration:.2f} 秒")
        print(f"  ✓ 回复: {result}")
    else:
        print(f"  ✗ 响应格式错误: {response}")
except Exception as e:
    print(f"  ✗ 失败: {e}")

# 测试 4: Embeddings
print("\n[4/4] 测试 Embeddings...")
try:
    start_time = time.time()
    
    response = requests.post(
        f"{EMB_BASE_URL}/v1/embeddings",
        json={
            "model": "bge-m3",
            "input": ["Hello world", "你好世界"]
        },
        timeout=60
    ).json()
    
    duration = time.time() - start_time
    
    if 'data' in response:
        emb_len = len(response['data'][0]['embedding'])
        print(f"  ✓ 响应时间: {duration:.2f} 秒")
        print(f"  ✓ Embedding 维度: {emb_len}")
        print(f"  ✓ 处理文本数: {len(response['data'])}")
        
        # 计算余弦相似度
        import numpy as np
        emb1 = np.array(response['data'][0]['embedding'])
        emb2 = np.array(response['data'][1]['embedding'])
        similarity = np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))
        print(f"  ✓ 相似度 (Hello vs 你好世界): {similarity:.4f}")
    else:
        print(f"  ✗ 响应格式错误: {response}")
except Exception as e:
    print(f"  ✗ 失败: {e}")

print("\n" + "=" * 60)
print("测试完成！")
print("=" * 60)

