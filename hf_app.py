import spaces  # لازم يكون السطر رقم 1 قبل gradio
import gradio as gr
from app.main import app as fastapi_app

@spaces.GPU
def ping():
    return "FairPrice-Agent is running!"

with gr.Blocks() as demo:
    gr.Markdown("## FairPrice-Agent")
    btn = gr.Button("Check Status")
    out = gr.Textbox(label="Status")
    btn.click(fn=ping, outputs=out)

demo.queue()
app = gr.mount_gradio_app(fastapi_app, demo, path="/gradio")