"""单张图片本地推理测试，默认 input/test.jpg → output/test.png。"""
import argparse
import time
from pathlib import Path
from server import BASE_DIR, WithoutBG, check_model_files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('input', nargs='?', default=str(BASE_DIR / 'input/test.jpg'))
    parser.add_argument('-o', '--output', default=str(BASE_DIR / 'output/test.png'))
    args = parser.parse_args()
    source, target = Path(args.input), Path(args.output)
    if not source.is_file():
        parser.error(f'输入文件不存在: {source}')
    check_model_files()
    start = time.perf_counter()
    model = WithoutBG.open_weights()
    print(f'模型对象初始化: {time.perf_counter() - start:.2f}s')
    start = time.perf_counter()
    result = model.remove_background(str(source), progress_callback=lambda p: print(f'\r进度: {p * 100:.0f}%', end='', flush=True))
    target.parent.mkdir(parents=True, exist_ok=True)
    result.save(target, format='PNG')
    print(f'\n完成: {time.perf_counter() - start:.2f}s; {result.size}; {result.mode}; {target}')


if __name__ == '__main__':
    main()
