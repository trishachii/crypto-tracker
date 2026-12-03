from pptx import Presentation

prs = Presentation('PPT_Template1.pptx')
s1 = prs.slides[0]
print("=== SLIDE 1 ===")
for shape in s1.shapes:
    print(f"Shape {shape.name}:")
    if shape.has_text_frame:
        for p in shape.text_frame.paragraphs:
            print(f"  P: '{p.text}'")
            for r in p.runs:
                color = r.font.color.rgb if r.font.color and r.font.color.type == 1 else 'None'
                print(f"    R: '{r.text}' font={r.font.name} sz={r.font.size.pt if r.font.size else None} b={r.font.bold} c={color}")

print("\n=== SLIDE 2 ===")
s2 = prs.slides[1]
for shape in s2.shapes:
    print(f"Shape {shape.name}:")
    if shape.has_text_frame:
        for p in shape.text_frame.paragraphs:
            print(f"  P: '{p.text}'")
            for r in p.runs:
                color = r.font.color.rgb if r.font.color and r.font.color.type == 1 else 'None'
                print(f"    R: '{r.text}' font={r.font.name} sz={r.font.size.pt if r.font.size else None} b={r.font.bold} c={color}")
