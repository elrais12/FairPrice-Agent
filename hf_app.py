import gradio as gr
import spaces
from app.main import app as fastapi_app


@spaces.GPU
def ping():
    return "FairPrice-Agent is running!"


with gr.Blocks() as demo:
    gr.Markdown("## FairPrice-Agent")
    btn = gr.Button("Check Status")
    out = gr.Textbox(label="Status")
    btn.click(fn=ping, outputs=out)

app = gr.mount_gradio_app(fastapi_app, demo, path="/gradio")

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860, app=app)