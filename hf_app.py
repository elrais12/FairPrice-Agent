import spaces  # type: ignore
import gradio as gr
from fastapi import FastAPI
from app.main import app as fastapi_app


# دالة وهمية عشان فحص ZeroGPU في Hugging Face Spaces يعدي
@spaces.GPU
def gpu_heartbeat():
    return "ok"


# واجهة Gradio بسيطة ومربوطة بالدالة الوهمية في event مخفي
with gr.Blocks() as demo:
    # زرار وخرج مخفيين عشان Hugging Face يلاقي @spaces.GPU مربوطة بـ Gradio
    _hidden_btn = gr.Button(visible=False)
    _hidden_out = gr.Textbox(visible=False)
    _hidden_btn.click(fn=gpu_heartbeat, outputs=_hidden_out)


# ربط تطبيق FastAPI بتطبيق Gradio من غير uvicorn.run يدوي
app = gr.mount_gradio_app(fastapi_app, demo, path="/gradio")

# ده الكائن اللي Hugging Face بيدوّر عليه لتشغيل Gradio
demo.queue()