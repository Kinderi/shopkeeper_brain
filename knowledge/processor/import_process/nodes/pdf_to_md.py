import hashlib
import io
import re
import subprocess
from pathlib import Path
from typing import Tuple

import json

import base64

from PIL import Image
from mineru.parser import parse

from knowledge.processor.import_process.base import BaseNode, setup_logging
from knowledge.processor.import_process.exceptions import ValidationError, FileProcessingError, PdfConversionError
from knowledge.processor.import_process.state import ImportGraphState

_IMG_PAT = re.compile(r'!\[([^\]]*)\]\(data:image/([a-zA-Z]+);base64,([A-Za-z0-9+/=]+)\)')


def extract_base64_images(md_text: str, imgdir: Path) -> Tuple[str, int]:
    """
    将 markdown 中 base64 内嵌的图片落地为独立文件，并把引用改写为旧版 images/xxx.jpg 形式。
    webp 等格式自动转 jpg；含透明通道的图存 png。便于直接上传 MinIO。
    :param md_text: result.markdown() 得到的原始 markdown
    :param imgdir:  图片输出目录（一般为 输出目录/images）
    :return: (改写后的 markdown, 提取到的图片数量)
    """
    imgdir = Path(imgdir)
    imgdir.mkdir(parents=True, exist_ok=True)
    count = [0]

    def repl(m):
        alt, fmt, b64 = m.group(1), m.group(2).lower(), m.group(3)
        raw = base64.b64decode(b64)
        stem = hashlib.md5(raw).hexdigest()
        im = Image.open(io.BytesIO(raw))
        im.load()
        if im.mode in ('RGBA', 'LA', 'P'):
            rgba = im.convert('RGBA')
            if rgba.getchannel('A').getextrema()[0] < 255:
                ext, out = 'png', rgba
            else:
                ext, out = 'jpg', rgba.convert('RGB')
        else:
            ext, out = 'jpg', (im.convert('RGB') if im.mode != 'RGB' else im)
        path = imgdir / f'{stem}.{ext}'
        if ext == 'jpg':
            out.save(path, 'JPEG', quality=95)
        else:
            out.save(path, 'PNG')
        count[0] += 1
        return f'![{alt}](images/{stem}.{ext})'

    new_md = _IMG_PAT.sub(repl, md_text)
    return new_md, count[0]

class PdfToMdNode(BaseNode):
    """
        用MinerU 将上传的pdf文件转换为MarkDown

        # 单文件转 Markdown
        mineru-kit parse \"D:\\dmlx\\PycharmProjects\\doc\\万用表RS-12的使用.pdf" -o "D:\\dmlx\\PycharmProjects\temp_dir\test.md" --tier standard

        # 批量目录，输出 zip（内含 md + json + 图片）
        mineru-kit parse "D:\\dmlx\\PycharmProjects\\doc" -o "D:\\dmlx\\PycharmProjects\temp_dir\" --format zip --pages all --tier standard
    """
    name = "pdf_to_md"

    def process(self, state: ImportGraphState) -> ImportGraphState:
        """
        用MinerU 将上传的pdf文件转换为MarkDown
        :param state:
            state = {
                "is_pdf_read_enabled": True,
                "is_md_read_enabled": False,
                "import_file_path": "D:\\dmlx\\PycharmProjects\\doc\\万用表RS-12的使用.pdf",
                "file_dir": "D:\\dmlx\\PycharmProjects\temp_dir\",
            }
        :return:
        """
        # 1.参数校验
        import_file_path_obj, file_dir_path_obj = self._validate_state_inputs_path(state)

        # 2.用mineru命令将pdf转换为md
        processed_code = self._execute_mineru(import_file_path_obj, file_dir_path_obj)

        if processed_code == 0:
            self.logger.info(f"PDF转MD成功{import_file_path_obj} - 输出{file_dir_path_obj}")
        else:
            self.logger.error("PDF转MD失败")
            raise PdfConversionError("PDF转MD失败")

        # 3.获取md文件路径
        md_path = self._get_md_paths(import_file_path_obj, file_dir_path_obj)
        # 4.修改状态并返回
        state['md_path'] = md_path

        return state


    def _validate_state_inputs_path(self, state: ImportGraphState) -> Tuple[Path, Path]:
        """
        校验输入参数：文件路径，输出目录
        :param state:
        :return:
        """
        import_file_path = state.get("import_file_path", "")
        file_dir = state.get("file_dir", "")

        if not import_file_path:
            raise ValidationError("输入文件路径为空", self.name)

        import_file_path_obj = Path(import_file_path)

        if not file_dir:
            raise ValidationError("输出目录为空", self.name)

        import_file_path_obj = Path(import_file_path)

        if not import_file_path_obj.exists():
            raise FileProcessingError("输入文件路径不存在", self.name)

        if not file_dir:
            file_dir = import_file_path_obj.parent  # 如果输出路径不存在，就用输入文件的父路径作为输出路径 也就是doc

        file_dir_path_obj = Path(file_dir)

        return import_file_path_obj, file_dir_path_obj

    def _execute_mineru(self, import_file_path_obj, file_dir_path_obj) -> int:
        # 直接调用 Python API 解析
        result = parse(
            str(import_file_path_obj),
            tier="standard",
            ocr_mode="txt",
            page_range="all"
        )

        # 确保输出目录存在
        file_dir_path_obj.mkdir(parents=True, exist_ok=True)

        # 直接将结果写入 md 和 json 文件
        md_text = result.markdown()
        imgdir = file_dir_path_obj / "images"
        md_text, n_imgs = extract_base64_images(md_text, imgdir)

        # 直接将结果写入 md 和 json 文件
        md_file = file_dir_path_obj / f"{import_file_path_obj.stem}.md"
        json_file = file_dir_path_obj / f"{import_file_path_obj.stem}.json"

        md_file.write_text(md_text, encoding="utf-8")
        json_file.write_text(result.to_json(), encoding="utf-8")

        self.logger.info(f"已分离 {n_imgs} 张图片 -> {imgdir}")
        return 0

    def _get_md_paths(self, import_file_path_obj, file_dir_path_obj) -> str:

        md_path = file_dir_path_obj / f"{import_file_path_obj.stem}.md"
        return str(md_path)


if __name__ == "__main__":

    setup_logging()

    import_file_path = "D:\\dmlx\\PycharmProjects\\doc\\万用表RS-12的使用.pdf"
    file_dir = "D:\\dmlx\\PycharmProjects\\temp_dir"
    state = {
        "is_pdf_read_enabled": True,
        "is_md_read_enabled": False,
        "import_file_path": import_file_path,
        "file_dir": file_dir,
    }

    pdfToMdNode = PdfToMdNode()
    processed_state = pdfToMdNode(state) # __call__ -> process()

    # entry.process(state)

    print(json.dumps(processed_state, indent=4, ensure_ascii=False))