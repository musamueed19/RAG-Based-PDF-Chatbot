"""NiceGUI chat interface for streaming chatbot."""

import asyncio
import json

import httpx
from nicegui import ui

# Dark theme and layout
PAGE_CLASS = "min-h-screen w-full bg-slate-900 flex flex-col"
CONTAINER_CLASS = "w-full max-w-4xl mx-auto p-4 flex flex-col gap-4 flex-1 min-h-screen"
CARD_CLASS = "w-full p-4 bg-slate-800 rounded-xl border border-slate-700"
CHAT_AREA_CLASS = (
    "w-full flex-1 rounded-xl p-4 overflow-y-auto "
    "bg-slate-800/50 border border-slate-700 min-h-[320px] max-h-[60vh]"
)
USER_BUBBLE = "max-w-[85%] ml-auto rounded-2xl rounded-tr-md px-4 py-2.5 bg-cyan-600 text-white"
BOT_BUBBLE = (
    "max-w-[85%] mr-auto rounded-2xl rounded-tl-md px-4 py-2.5 "
    "bg-slate-700 text-slate-100 border border-slate-600"
)


def create_chat_ui() -> None:
    async def check_upload_status(
        file_id: str, status_label: ui.label, filename: str
    ) -> None:
        """Poll upload status until processing is complete."""
        max_attempts = 60
        attempt = 0
        async with httpx.AsyncClient(timeout=10.0) as client:
            while attempt < max_attempts:
                await asyncio.sleep(5)
                try:
                    response = await client.get(
                        f"http://localhost:8000/api/upload/status/{file_id}",
                    )
                    if response.status_code == 200:
                        result = response.json()
                        status_value = result.get("status", "").lower()
                        if "completed" in status_value or "success" in status_value:
                            status_label.text = "Ready"
                            status_label.classes("text-sm text-green-400")
                            return
                        if "failed" in status_value or "error" in status_value:
                            status_label.text = "Failed"
                            status_label.classes("text-sm text-red-400")
                            return
                        status_label.text = "Processing..."
                        status_label.classes("text-sm text-amber-400")
                    attempt += 1
                except Exception:
                    attempt += 1
            status_label.text = "Timeout"
            status_label.classes("text-sm text-orange-400")

    async def handle_pdf_upload(e) -> None:
        """Handle PDF file upload with async status updates."""
        upload_status.text = "Uploading..."
        upload_status.classes("text-sm text-cyan-400")
        try:
            uploaded_file = e.file
            filename = uploaded_file.name
            file_content = await uploaded_file.read()
            async with httpx.AsyncClient(timeout=120.0) as client:
                files = {"file": (filename, file_content, "application/pdf")}
                response = await client.post(
                    "http://localhost:8000/api/upload/pdf",
                    files=files,
                )
                if response.status_code == 200:
                    result = response.json()
                    file_id = result.get("file_id")
                    filename = result.get("filename")
                    upload_status.text = f"Processing {filename}..."
                    upload_status.classes("text-sm text-amber-400")
                    with uploaded_files_container:
                        with ui.row().classes(
                            "items-center gap-1.5 px-2.5 py-1.5 bg-slate-700/80 "
                            "rounded-lg shrink-0 max-w-[240px]"
                        ):
                            ui.icon("description", size="xs").classes(
                                "text-slate-400 shrink-0"
                            )
                            ui.label(filename).classes(
                                "text-slate-300 text-sm truncate min-w-0 flex-1"
                            )
                            file_status = ui.label("…").classes(
                                "text-xs text-amber-400 shrink-0"
                            )
                    await check_upload_status(file_id, file_status, filename)
                else:
                    error_msg = response.json().get("detail", "Upload failed")
                    upload_status.text = f"Error: {error_msg}"
                    upload_status.classes("text-sm text-red-400")
        except Exception as e:
            upload_status.text = f"Upload error: {str(e)}"
            upload_status.classes("text-sm text-red-400")

    async def send_message() -> None:
        """Send message and stream response."""
        nonlocal session_id
        message = message_input.value.strip()
        if not message:
            return
        message_input.disable()
        send_button.disable()
        status_label.text = "Sending..."
        with messages_container:
            row = ui.row().classes("w-full justify-end")
            with row:
                ui.label(message).classes(USER_BUBBLE)
        message_input.value = ""
        with messages_container:
            response_row = ui.row().classes("w-full justify-start")
            with response_row:
                response_content = ui.label("").classes(BOT_BUBBLE)
        try:
            status_label.text = "Streaming response..."
            async with httpx.AsyncClient(timeout=60.0) as client:
                async with client.stream(
                    "POST",
                    "http://localhost:8000/api/chat/stream",
                    json={"message": message, "session_id": session_id},
                    headers={"Accept": "text/event-stream"},
                ) as response:
                    if response.status_code != 200:
                        error_text = await response.aread()
                        response_content.text = (
                            f"Error: {response.status_code} - {error_text.decode()}"
                        )
                        status_label.text = "Error occurred"
                        return
                    buffer = ""
                    async for chunk in response.aiter_text():
                        buffer += chunk
                        while "\n\n" in buffer:
                            block, buffer = buffer.split("\n\n", 1)
                            lines = block.strip().split("\n")
                            event_type = ""
                            data_payload = ""
                            for line in lines:
                                if line.startswith("event: "):
                                    event_type = line[7:].strip()
                                elif line.startswith("data: "):
                                    data_payload = line[6:]
                            if event_type == "meta" and data_payload:
                                try:
                                    meta = json.loads(data_payload)
                                    session_id = meta.get("session_id") or session_id
                                except Exception:
                                    pass
                            elif event_type == "status":
                                status_label.text = data_payload or "Processing..."
                            elif event_type == "token":
                                text = data_payload.replace("\\n", "\n").replace(
                                    "\\r", "\r"
                                )
                                response_content.text = (
                                    response_content.text + text
                                )
                                await asyncio.sleep(0.01)
                            elif event_type == "done":
                                status_label.text = ""
                            elif event_type == "error" and data_payload:
                                try:
                                    err = json.loads(data_payload)
                                    response_content.text = err.get(
                                        "message", data_payload
                                    )
                                except Exception:
                                    response_content.text = data_payload
                                status_label.text = "Error occurred"
            if status_label.text != "Error occurred":
                status_label.text = ""
        except httpx.RequestError as e:
            response_content.text = f"Connection error: {str(e)}"
            status_label.text = "Connection failed"
        except Exception as e:
            response_content.text = f"Error: {str(e)}"
            status_label.text = "Error occurred"
        finally:
            message_input.enable()
            send_button.enable()

    ui.page_title("Document Chat")
    ui.dark_mode(True)

    session_id: str | None = None

    with ui.column().classes(PAGE_CLASS):
        with ui.column().classes(CONTAINER_CLASS):
            ui.label("Document Chat").classes(
                "text-2xl font-bold text-slate-100"
            )

            # Upload: hidden input + drop zone trigger
            with ui.card().classes(CARD_CLASS):
                file_upload = ui.upload(
                    on_upload=handle_pdf_upload,
                    auto_upload=True,
                    max_file_size=10 * 1024 * 1024,
                ).classes("hidden")
                file_upload.props('accept=".pdf"')
                def _pick_files() -> None:
                    file_upload.run_method("pickFiles")

                with ui.row().classes(
                    "w-full gap-3 items-center p-3 rounded-lg border-2 border-dashed "
                    "border-slate-600 hover:border-cyan-500/50 cursor-pointer"
                ).on("click", _pick_files):
                    ui.icon("upload_file", size="24px").classes("text-slate-400")
                    ui.label("Drop PDF here or click to browse").classes(
                        "text-slate-400"
                    )
                    upload_status = ui.label("").classes(
                        "text-sm text-slate-400 ml-auto"
                    )

            # Compact single-line list of uploaded docs
            uploaded_files_container = ui.row().classes(
                "w-full gap-2 flex-wrap items-center"
            )

            with ui.column().classes(CHAT_AREA_CLASS):
                messages_container = ui.column().classes(
                    "w-full gap-3"
                )

            with ui.row().classes(
                "w-full gap-2 items-center p-2 rounded-xl bg-slate-800 border border-slate-600"
            ):
                message_input = ui.input(
                    placeholder="Type your message..."
                ).classes(
                    "flex-1 border-0 bg-transparent text-slate-100 placeholder-slate-500 "
                    "px-4 py-2.5 min-w-0"
                ).style("box-shadow: none")
                send_button = ui.button(
                    on_click=send_message
                ).classes("rounded-full p-3 bg-cyan-600 hover:bg-cyan-500 shrink-0")
                with send_button:
                    ui.icon("send", size="20px").classes("text-white")

            async def on_enter() -> None:
                await send_message()

            message_input.on("keydown.enter", on_enter)

            status_label = ui.label("").classes(
                "text-sm text-slate-500"
            )
