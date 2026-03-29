#!/usr/bin/env python3
"""生成头条文章 docx"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

_PROJECT_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
IMG_DIR = os.path.join(_PROJECT_ROOT, 'data', 'images')
OUT = os.path.join(_PROJECT_ROOT, 'data', '身体开始变瘦的几个征兆.docx')

doc = Document()

# 全局样式
style = doc.styles['Normal']
style.font.name = '微软雅黑'
style.font.size = Pt(11)
style.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
style.paragraph_format.line_spacing = 1.5
style.paragraph_format.space_after = Pt(6)

def add_text(text, bold=False, size=None, align=None):
    p = doc.add_paragraph()
    if align:
        p.alignment = align
    run = p.add_run(text)
    run.bold = bold
    if size:
        run.font.size = Pt(size)
    run.font.name = '微软雅黑'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    return p

def add_image(filename, width_cm=14):
    path = os.path.join(IMG_DIR, filename)
    if os.path.exists(path):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(path, width=Cm(width_cm))
    else:
        print(f"⚠️ 图片不存在: {path}")

# ========== 标题 ==========
add_text('身体开始变瘦的几个征兆', bold=True, size=20, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()  # 空行

# ========== 正文 ==========

add_text(
    '很多人减肥，天天盯着体重秤，重了零点几斤就焦虑。'
    '但体重受水分、排便、称重时间影响很大，光看数字容易崩溃。'
    '其实身体比秤诚实，它会通过细微变化告诉你：脂肪正在离开。'
)

add_text('如果你有下面这些变化，恭喜，身体真的在变瘦。')

add_image('loose_clothes.jpg')

# 征兆1
add_text('一、衣服变松了，尤其是腰和大腿', bold=True, size=13)

add_text(
    '这是最直观的信号。可能体重没怎么掉，但以前紧绷的裤子，'
    '腰那里能塞进一个拳头了；大腿内侧不再磨得慌。'
    '很多人忽略这点，因为体重没变就觉得没效果。'
    '其实肌肉密度比脂肪大，你在减脂的同时可能在增肌，'
    '体重不变但围度在缩小。下次别光称重，拿软尺量量腰围，那个数字比秤靠谱。'
)

add_image('face_slim.jpg')

# 征兆2
add_text('二、脸变小了，下颌线出来了', bold=True, size=13)

add_text(
    '脂肪最先堆积也最先消耗的地方之一就是脸。'
    '同事开始问"最近是不是瘦了"，多半是因为脸变化最明显。'
    '双下巴没那么突出了，拍照不用使劲找角度了，'
    '侧脸线条清晰了——都是脸部脂肪在减少的信号。'
    '我朋友减肥第一个月才掉3斤，但整个人看起来像瘦了10斤，就是因为脸先瘦了。'
)

# 征兆3
add_text('三、精力变好了，不那么容易累了', bold=True, size=13)

add_text(
    '以前爬三层楼就喘，现在六层上去脸不红心不跳；'
    '以前下午两点必须咖啡续命，现在精神头还挺足。'
    '这说明代谢在改善，心肺功能在提升。'
    '体重减轻后身体负担变小，同样的活动量消耗占比更低，自然不那么累。'
    '如果吃完饭开始想出去走走而不是瘫沙发上，更是好兆头。'
)

add_image('energetic.jpg')

# 征兆4
add_text('四、口味变了，不再馋那些重口味的东西', bold=True, size=13)

add_text(
    '这个变化很神奇。坚持一段时间健康饮食后，味蕾会"重置"。'
    '以前觉得鸡胸肉难以下咽，现在吃着居然还行；以前无辣不欢，'
    '现在偶尔吃火锅反而觉得太油腻。这不是压抑欲望，'
    '而是身体真的适应了新的饮食模式。'
    '当奶茶放到面前你第一反应是"太甜了"，说明饮食习惯已经质变了。'
)

add_image('healthy_food.jpg')

# 征兆5
add_text('五、睡眠质量变好了', bold=True, size=13)

add_text(
    '很多偏胖的人有个共同困扰：打呼噜、睡不踏实、早起还是累。'
    '体重开始下降后，这些情况会明显改善。'
    '特别是不再打呼噜、半夜不怎么醒了，基本可以确定体重在往好的方向走。'
    '反过来，好睡眠又能促进减脂，形成正向循环。'
)

add_image('good_sleep.jpg')

# 征兆6
add_text('六、排便变规律了', bold=True, size=13)

add_text(
    '这个不太好意思说，但确实是重要信号。'
    '减肥中多喝水、多吃蔬菜粗粮，肠道会越来越"听话"。'
    '每天定时排便，不便秘不拉肚子，说明肠道菌群在变好，'
    '新陈代谢在加速，身体在更有效地消耗热量。'
)

# 结尾
doc.add_paragraph()
add_text(
    '最后说一句，减肥急不得。体重有波动很正常，'
    '别因为秤上数字没动就觉得白费力气。'
    '身体的变化是一点一点积累的，当你注意到这些征兆，'
    '说明努力已经在起作用了。保持节奏，相信过程。'
)

add_text(
    '（图片来源：Pexels，免费商用）',
    size=9
)

doc.save(OUT)
print(f"✅ 文章已生成: {OUT}")

# 统计字数
total = 0
for p in doc.paragraphs:
    total += len(p.text)
print(f"📊 正文字数: {total} 字")
