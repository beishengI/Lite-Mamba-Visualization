"""
Qwen3-VL-32B-Instruct 增强版推理脚本
支持图像、文本推理 (暂未实现视频，需要OpenCV)
集成性能监控与采样参数
"""

import torch
from transformers import Qwen3VLForConditionalGeneration, AutoTokenizer, AutoProcessor
from PIL import Image
import argparse
import json
import os
import time
import warnings

warnings.filterwarnings('ignore')

# 配置常量
MODEL_PATH = '/home/zhangdd/qwen3vl_project/Qwen3-VL-32B/Qwen/Qwen3-VL-32B-Instruct'

def main():
    parser = argparse.ArgumentParser(description='Qwen3-VL 增强推理脚本')
    parser.add_argument('--type', type=str, choices=['image', 'text'], default='text', help='推理类型: image 或 text')
    parser.add_argument('--image', type=str, help='图像路径（仅图像推理需要）')
    parser.add_argument('--prompt', type=str, required=True, help='提示词')
    parser.add_argument('--max_tokens', type=int, default=512, help='最大生成token数')
    parser.add_argument('--temperature', type=float, default=0.7, help='采样温度 (0.0-1.0)')
    parser.add_argument('--top_p', type=float, default=0.8, help='核采样概率')
    parser.add_argument('--output', type=str, default='inference_result.json', help='输出文件')
    args = parser.parse_args()

    print("🚀 正在加载模型...")
    load_start_time = time.time()

    # 1. 加载模型资源
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, trust_remote_code=True)
    processor = AutoProcessor.from_pretrained(MODEL_PATH, trust_remote_code=True)
    
    model = Qwen3VLForConditionalGeneration.from_pretrained(
        MODEL_PATH,
        torch_dtype=torch.bfloat16,
        device_map="auto",
        trust_remote_code=True,
        low_cpu_mem_usage=True
    ).eval()
    
    load_time = time.time() - load_start_time
    print(f"✅ 模型加载完成！耗时: {load_time:.2f}s | 参数量: {model.num_parameters() / 1e9:.2f}B")

    # 2. 准备输入
    try:
        if args.type == 'image':
            if not args.image:
                raise ValueError("图像推理需要指定 --image 参数")
            if not os.path.exists(args.image):
                raise FileNotFoundError(f"图像文件不存在: {args.image}")
            
            image = Image.open(args.image).convert('RGB')
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "image", "image": args.image},
                        {"type": "text", "text": args.prompt}
                    ]
                }
            ]
            text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            inputs = processor(text=[text], images=[image], return_tensors="pt")
            
        else: # text
            messages = [{"role": "user", "content": args.prompt}]
            text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            # 规范的纯文本处理
            inputs = processor(text=[text], return_tensors="pt")
        
        inputs = {k: v.to(model.device) for k, v in inputs.items()}
        
    except Exception as e:
        print(f"❌ 输入处理失败: {e}")
        return

    # 3. 执行推理
    print("🧠 正在生成回答...")
    infer_start_time = time.time()

    try:
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=args.max_tokens,
                temperature=args.temperature,
                top_p=args.top_p,
                do_sample=True if args.temperature > 0 else False,
                pad_token_id=tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id
            )
        
        infer_time = time.time() - infer_start_time
        generated_ids = outputs[0][inputs['input_ids'].shape[1]:]
        generated_text = tokenizer.decode(generated_ids, skip_special_tokens=True)
        
    except torch.cuda.OutOfMemoryError:
        print("❌ 显存不足 (CUDA OOM)，请尝试减小 max_tokens 或使用更小的模型。")
        torch.cuda.empty_cache()
        return
    except Exception as e:
        print(f"❌ 推理过程出错: {e}")
        return

    # 4. 结果输出与保存
    print("\n" + "=" * 60)
    print("📝 推理结果")
    print("=" * 60)
    print(generated_text)
    print("=" * 60)
    print(f"⏱️ 推理耗时: {infer_time:.2f}s")

    output_data = {
        'status': 'success',
        'type': args.type,
        'prompt': args.prompt,
        'result': generated_text,
        'timestamp': time.strftime("%Y-%m-%d %H:%M:%S"),
        'latency_seconds': round(infer_time, 2),
        'model_load_time': round(load_time, 2),
        'params': {
            'max_tokens': args.max_tokens,
            'temperature': args.temperature,
            'top_p': args.top_p
        }
    }
    
    if args.type == 'image':
        output_data['image'] = args.image

    try:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        print(f"💾 结果已保存到: {args.output}")
    except Exception as e:
        print(f"⚠️ 保存结果文件失败: {e}")

    # 清理
    torch.cuda.empty_cache()
    print("🏁 程序完成。")

if __name__ == "__main__":
    main()
