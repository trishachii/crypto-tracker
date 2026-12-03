from pptx import Presentation

prs = Presentation('PPT_Template1.pptx')
print(f"Slide Dimensions: {prs.slide_width.inches:.2f} x {prs.slide_height.inches:.2f} inches")

print("\n--- Slide Layouts available in Master ---")
for idx, layout in enumerate(prs.slide_layouts):
    print(f"Layout {idx}: {layout.name}")

print("\n--- Detailed Shapes on each Slide ---")
for i, slide in enumerate(prs.slides):
    title = slide.shapes.title.text if slide.shapes.title else "NO TITLE"
    print(f"\n================ Slide {i+1}: {title} (Layout: {slide.slide_layout.name}) ================")
    for s in slide.shapes:
        txt = s.text_frame.text.replace('\n', ' \\n ') if s.has_text_frame else "[Non-text shape]"
        print(f"  Shape [{s.name}] (left={s.left/914400:.2f}\", top={s.top/914400:.2f}\", w={s.width/914400:.2f}\", h={s.height/914400:.2f}\"): {txt[:120]}")
