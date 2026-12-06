"""从桌面的凭据文件读 base_url/model/api_key，跑第二模型复现。

密钥只在进程内存里，不打印、不落盘。
用法：python probe/run_with_creds.py --tag qwen4 [--limit 2]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))

CRED = os.path.join(os.path.expanduser("~"), "Desktop", "111.txt")


def grab(raw, key):
    m = re.search(rf"{key}\s*[:=]\s*(\S+)", raw, re.I)
    return m.group(1).strip() if m else None


def main():
    raw = open(CRED, encoding="utf-8", errors="replace").read()
    base, model, key = grab(raw, "base_url"), grab(raw, "model"), grab(raw, "api_key")
    if not (base and model and key):
        print("凭据文件缺字段"); return 1
    print(f"base={base}\nmodel={model}\nkey= masked(len={len(key)})")

    argv = ["second_model.py", "--base-url", base, "--model", model,
            "--api-key", key, "--tag", "qwen4"]
    argv += sys.argv[1:]
    sys.argv = argv
    from probe import second_model
    return second_model.main()


if __name__ == "__main__":
    sys.exit(main())
