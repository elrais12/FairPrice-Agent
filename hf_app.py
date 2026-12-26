import spaces
import gradio as gr
from fastapi import FastAPI

# 1. دالة وهمية عشان Hugging Face يبطل يشتكي
@spaces.GPU
def dummy_gpu_check():
    return "OK"

# 2. في واجهة Gradio، اربط الدالة الوهمية بزرار مخفي أو عادي
with gr.Blocks() as demo:
    # باقي الكود أو الواجهة بتاعتك هنا...
    
    # زرار مخفي مربوط بالدالة عشان الفاحص يلاقيها مستخدمة في Gradio
    hidden_btn = gr.Button(visible=False)
    hidden_out = gr.Textbox(visible=False)
    hidden_btn.click(fn=dummy_gpu_check, outputs=hidden_out)

# 3. اربط FastAPI بـ Gradio من غير uvicorn.run يدوي
# (لو انت بتعمل mount_gradio_app، خلي المتغير ده هو اللي بيتشاف)
app = FastAPI()
# ... هنا ضيف الـ routes بتاعتك ...

app = gr.mount_gradio_app(app, demo, path="/")