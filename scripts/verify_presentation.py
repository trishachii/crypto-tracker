"""
verify_presentation.py
Inspects generated Project_Presentation_Shacchi_Tripathi.pptx to verify all slides.
"""

from pptx import Presentation

prs = Presentation("Project_Presentation_Shacchi_Tripathi.pptx")
print(f"Total Slides: {len(prs.slides)}")
print(f"Dimensions: {prs.slide_width / 914400:.2f} x {prs.slide_height / 914400:.2f} inches\n")

for i, slide in enumerate(prs.slides):
    titles = []
    text_previews = []
    for shape in slide.shapes:
        if shape.has_text_frame:
            for p in shape.text_frame.paragraphs:
                txt = p.text.strip()
                if txt:
                    if shape.name.startswith("Title") or len(titles) == 0:
                        titles.append(txt)
                    else:
                        text_previews.append(txt[:50])
                        
    title_display = titles[0] if titles else "NO TITLE"
    print(f"Slide {i+1:2d}: {title_display[:55]:<55} | Shapes: {len(slide.shapes):2d} | Text snippets: {len(text_previews)}")

print("\n--- Slide 1 Text Check ---")
for s in prs.slides[0].shapes:
    if s.has_text_frame:
        print(f"[{s.name}]: {s.text_frame.text[:100]}...")

print("\n--- Slide 17 Text Check ---")
for s in prs.slides[16].shapes:
    if s.has_text_frame:
        print(f"[{s.name}]: {s.text_frame.text[:100]}...")
