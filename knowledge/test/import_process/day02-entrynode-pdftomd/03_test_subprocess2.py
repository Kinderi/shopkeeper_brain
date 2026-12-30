import os
import subprocess

# 显式设置环境变量（确保 MinerU 使用本地模型）
os.environ['MINERU_MODEL_SOURCE'] = 'local'  # 使用本地模型
os.environ['MODELSCOPE_CACHE'] = r'D:\ai_models\modelscope_cache'  # 指定缓存路径
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'

print("✅ 环境变量已配置")
print(f"   MINERU_MODEL_SOURCE = {os.environ.get('MINERU_MODEL_SOURCE')}")
print(f"   MODELSCOPE_CACHE = {os.environ.get('MODELSCOPE_CACHE')}")
print()


def run_mineru_batch():
    cmd = [
        "mineru-kit", "parse",
        r"D:\dmlx\PycharmProjects\doc",
        "-o", r"D:\dmlx\PycharmProjects\temp_dir",
        "--format", "zip",
        "--pages", "all",
        "--tier", "standard",
    ]

    print(f"🚀 执行命令: {' '.join(cmd)}")

    proc = subprocess.Popen(
        args=cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    for line in proc.stdout:
        print(line.rstrip())

    return_code = proc.wait()
    print(f"✅ 进程结束，返回码: {return_code}")
    return return_code


# 【关键修复】调用函数
if __name__ == "__main__":
    run_mineru_batch()