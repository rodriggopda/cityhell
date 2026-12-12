#!/usr/bin/env python3
"""Gera um modelo .glb texturizado a partir de uma imagem A-pose via Hugging Face Space Hunyuan3D-2."""

import json
import os
import subprocess
import sys
import urllib.request

SPACE_HOST = "https://tencent-hunyuan3d-2.hf.space"


def upload_image(image_path):
    cmd = [
        "curl",
        "-sS",
        "-f",
        "-F",
        f"files=@{image_path}",
        f"{SPACE_HOST}/upload",
    ]
    out = subprocess.check_output(cmd, text=True)
    paths = json.loads(out)
    if not paths:
        raise RuntimeError(f"Upload falhou: {out}")
    return paths[0]


def generate_glb(image_path, out_glb, steps=30, guidance=5.0, octree=256, seed=1234):
    print(f"[hunyuan3d] Enviando {image_path}...", flush=True)
    remote_path = upload_image(image_path)
    print(f"[hunyuan3d] Upload ok: {remote_path}", flush=True)

    payload = {
        "data": [
            None,
            {
                "path": remote_path,
                "orig_name": os.path.basename(image_path),
                "meta": {"_type": "gradio.FileData"},
            },
            None,
            None,
            None,
            None,
            steps,
            guidance,
            seed,
            octree,
            True,
            8000,
            False,
        ]
    }
    req = urllib.request.Request(
        f"{SPACE_HOST}/call/generation_all",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    event_id = res.get("event_id")
    if not event_id:
        raise RuntimeError(f"Sem event_id: {res}")
    print(f"[hunyuan3d] Job criado: {event_id}. Aguardando GPU...", flush=True)

    stream_url = f"{SPACE_HOST}/call/generation_all/{event_id}"
    req = urllib.request.Request(stream_url, headers={"Accept": "text/event-stream"})
    event_name = None
    final_data = None
    with urllib.request.urlopen(req, timeout=600) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8", errors="replace").strip()
            if line.startswith("event:"):
                event_name = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                data_str = line.split(":", 1)[1].strip()
                if event_name == "complete":
                    final_data = json.loads(data_str)
                    break
                elif event_name == "error":
                    raise RuntimeError(f"Erro no Space: {data_str}")
                elif event_name == "heartbeat":
                    continue
                else:
                    print(f"[hunyuan3d] {event_name}: {data_str[:160]}", flush=True)

    if not final_data or len(final_data) < 2:
        raise RuntimeError(f"Resposta incompleta do Space: {final_data}")

    # Indice 1 eh a malha texturizada; fallback para indice 0 se ausente
    file_info = final_data[1] or final_data[0]
    dl_url = file_info.get("url")
    if not dl_url and file_info.get("path"):
        dl_url = f"{SPACE_HOST}/file={file_info['path']}"
    if not dl_url:
        raise RuntimeError(f"Sem URL de download: {file_info}")

    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    print(f"[hunyuan3d] Baixando GLB de {dl_url}...", flush=True)
    subprocess.check_call(["curl", "-sS", "-f", "-L", "-o", out_glb, dl_url])
    size_kb = os.path.getsize(out_glb) // 1024
    print(f"[hunyuan3d] Salvo em {out_glb} ({size_kb} KB)", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Uso: hunyuan3d_client.py <imagem_apose> <saida.glb>")
        sys.exit(1)
    generate_glb(sys.argv[1], sys.argv[2])
