import markdown
from bs4 import BeautifulSoup


def md_to_wechat_html(md_text: str) -> str:
    """将 Markdown 转换为带内联样式的微信公众号 HTML"""
    # 第一步：将 Markdown 转为 HTML
    html = markdown.markdown(
        md_text,
        extensions=["extra", "nl2br"],
    )

    # 第二步：使用 BeautifulSoup 注入内联样式
    soup = BeautifulSoup(html, "html.parser")

    # 正文段落
    for tag in soup.find_all(["p", "li"]):
        tag.attrs.setdefault("style", "")
        style = tag["style"]
        style += "font-size: 16px; color: #333; line-height: 1.8; margin-bottom: 10px;"
        tag["style"] = style.strip()

    # 标题
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        tag.attrs.setdefault("style", "")
        style = tag["style"]
        size = {"h1": "22px", "h2": "20px", "h3": "18px", "h4": "17px"}.get(tag.name, "16px")
        style += f"font-size: {size}; font-weight: bold; color: #222; margin-top: 20px; margin-bottom: 10px;"
        tag["style"] = style.strip()

    # 引用块
    for tag in soup.find_all("blockquote"):
        tag.attrs.setdefault("style", "")
        style = tag["style"]
        style += "background: #f5f5f5; padding: 10px 15px; border-left: 4px solid #07c160; margin: 15px 0; color: #555; font-size: 15px;"
        tag["style"] = style.strip()
        # 引用块内的段落重置样式
        for p in tag.find_all(["p", "li"]):
            p.attrs.setdefault("style", "")
            p_style = p["style"]
            p_style += "font-size: 15px; color: #555; line-height: 1.6; margin-bottom: 5px; background: transparent;"
            p["style"] = p_style.strip()

    # 加粗
    for tag in soup.find_all(["strong", "b"]):
        tag.attrs.setdefault("style", "")
        style = tag["style"]
        style += "font-weight: bold; color: #222;"
        tag["style"] = style.strip()

    # 图片（占位处理）
    for tag in soup.find_all("img"):
        tag.attrs.setdefault("style", "")
        style = tag["style"]
        style += "max-width: 100%; height: auto; margin: 15px 0; border-radius: 4px;"
        tag["style"] = style.strip()

    # 包装成完整的微信文章 HTML
    result = str(soup)
    wrapped = f"""\
<div style="max-width: 680px; margin: 0 auto; padding: 20px 15px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;">
{result}
</div>"""
    return wrapped
