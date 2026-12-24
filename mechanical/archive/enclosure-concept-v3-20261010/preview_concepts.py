from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parent
FONT='C:/Windows/Fonts/msyh.ttc'
BOLD='C:/Windows/Fonts/msyhbd.ttc'
title=ImageFont.truetype(BOLD,34)
caption=ImageFont.truetype(BOLD,25)
regular=ImageFont.truetype(FONT,23)
small=ImageFont.truetype(FONT,20)


def panel(sheet,basename,view,label,x,y,w,h):
    draw=ImageDraw.Draw(sheet)
    draw.text((x+10,y+8),label,font=caption,fill='#26342e')
    path=ROOT/'evidence'/f'{basename}_{view}.bmp'
    with Image.open(path) as im:
        im=im.convert('RGB')
        im.save(ROOT/f'{basename}_{view}.png')
        im.thumbnail((w,h-48),Image.Resampling.LANCZOS)
        sheet.paste(im,(x+(w-im.width)//2,y+48+(h-48-im.height)//2))


def main():
    sheet=Image.new('RGB',(1600,1280),'#f4f6f3')
    draw=ImageDraw.Draw(sheet)
    draw.text((32,18),'Record Companion · SolidWorks V3 实际模型',font=title,fill='#24332b')
    draw.text((32,70),'前向双喇叭 · 水平大盘 · 独立轴支撑 · 盘下固定柔光 · 厚生日挂件',font=regular,fill='#4b5a52')
    for name,label,x,y in [('compact_flat_complete','A 紧凑候选：小挂件平放',16,116),('compact_slot_complete','B 紧凑候选：小挂件插槽',812,116),('compact_flat_cutaway','A 拆板剖开：音腔／中央电子／轴系',16,652),('compact_slot_cutaway','B 拆板剖开：插槽与背面天线',812,652)]:
        panel(sheet,name,'isometric',label,x,y,772,512)
    draw.text((32,1200),'壳体336×202×108 mm；盘径146 mm；挂件3.5 mm包络／槽宽4.2 mm候选。',font=small,fill='#3d4c43')
    draw.text((32,1238),'本图来自原生SW导出。尺寸、颜色和部件包络用于静态布局审阅，尚非制造设计。',font=small,fill='#3d4c43')
    sheet.save(ROOT/'concept-comparison.png')
    sizes=Image.new('RGB',(1600,750),'#f4f6f3'); dr=ImageDraw.Draw(sizes)
    dr.text((32,18),'基准／紧凑候选：相同音腔与120×90主板占位',font=title,fill='#24332b')
    panel(sizes,'baseline_flat_complete','isometric','基准 356×210×108 mm',16,82,772,548)
    panel(sizes,'compact_flat_complete','isometric','紧凑 336×202×108 mm',812,82,772,548)
    dr.text((32,658),'各SW视图分别缩放适配；壳体包围盒体积减少9.21%，每侧原始腔仍为1.34848 L。',font=small,fill='#3d4c43')
    dr.text((32,696),'变化：中央横向少20 mm、腔后空余少8 mm；不缩主板或音腔。卡形仅展示圆／生日两种。',font=small,fill='#3d4c43')
    sizes.save(ROOT/'size-comparison.png')
    names=['baseline_flat_complete','compact_flat_complete','compact_slot_complete','compact_flat_cutaway','compact_slot_cutaway']
    labels=['基准平放','紧凑平放','紧凑插槽','平放拆板剖开','插槽拆板剖开']
    orthos=Image.new('RGB',(1800,2190),'#f4f6f3'); dr=ImageDraw.Draw(orthos)
    dr.text((28,15),'SolidWorks V3 · 前／上／右视图',font=title,fill='#24332b')
    for row,(name,label) in enumerate(zip(names,labels)):
        for col,(view,text) in enumerate(zip(('front','top','right'),('前','上','右'))):
            panel(orthos,name,view,label+' · '+text,10+col*600,72+row*416,580,404)
    orthos.save(ROOT/'orthographic-review.png')
    sections=Image.new('RGB',(1800,1040),'#f4f6f3'); dr=ImageDraw.Draw(sections)
    dr.text((28,18),'关键截面：原生零件实际切除半体后组成专用装配',font=title,fill='#24332b')
    for col,(name,view,label) in enumerate([('shaft_section','right','轴系实几何剖半 · 右视'),('flat_dock_section','isometric','平放座实几何剖半'),('slot_dock_section','right','插槽座实几何剖半 · 右视')]):
        panel(sections,name,view,label,10+col*600,85,580,790)
    for col,text in enumerate(['双626中心距18；6 mm独立轴承重','厚卡3.5；座面1.5；天线在卡下','厚卡3.5；槽4.2；天线在卡后']):
        dr.text((25+col*600,907),text,font=small,fill='#3d4c43')
    dr.text((28,972),'轴及电机等保留完整几何；本图为专用静态剖半装配，完整模型另存。实际配合和RF尚待验证。',font=small,fill='#3d4c43')
    sections.save(ROOT/'sections.png')
    print('Saved four actual-SW review sheets and individual PNG previews.')


if __name__=='__main__': main()
