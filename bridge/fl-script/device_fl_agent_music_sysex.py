# name=fl_agent_music Device Bridge
# url=https://github.com/cleomar/fl-agent-music
"""
bridge/fl-script/device_fl_agent_music_sysex.py
Script de Dispositivo MIDI para rodar no ambiente Python embutido do FL Studio 21.
Recebe comandos em quadros SysEx (ID não comercial 0x7D) e responde com estados e acks.
Suporta allowlist estrita: mixer.set_volume, mixer.set_pan, transporte, plugin.listar_parametros.
"""

import sys
import json

try:
    import mixer
    import channels
    import transport
    import plugins
    import device
    FL_STUDIO_ENV = True
except ImportError:
    FL_STUDIO_ENV = False

MANUFACTURER_ID = 0x7D

def OnInit():
    print("[fl_agent_music Bridge] Inicializado no FL Studio 21.")
    if FL_STUDIO_ENV:
        print("[fl_agent_music Bridge] Dispositivo pronto para conexões SysEx.")

def OnDeInit():
    print("[fl_agent_music Bridge] Desconectado.")

def processar_requisicao(req_json_str):
    try:
        req = json.loads(req_json_str)
        req_id = req.get("id")
        op = req.get("op")
        args = req.get("args", {})

        if op == "ping":
            return {"id": req_id, "ok": True, "dados": {"status": "conectado", "versao": "FL 21"}}

        if not FL_STUDIO_ENV:
            # Modo Simulação para testes de unidade
            if op == "mixer.set_volume":
                return {"id": req_id, "ok": True, "dados": {"anterior": 0.8, "atual": args.get("valor")}}
            return {"id": req_id, "ok": True, "dados": "mock_executado"}

        # Operações com API real do FL Studio
        if op == "mixer.set_volume":
            insert = int(args.get("insert", 0))
            valor = float(args.get("valor", 0.8)) # 0.0 a 1.0
            anterior = mixer.getTrackVolume(insert)
            mixer.setTrackVolume(insert, valor)
            return {"id": req_id, "ok": True, "dados": {"anterior": anterior, "atual": valor}}

        elif op == "mixer.set_pan":
            insert = int(args.get("insert", 0))
            pan = float(args.get("valor", 0.0)) # -1.0 a 1.0
            anterior = mixer.getTrackPan(insert)
            mixer.setTrackPan(insert, pan)
            return {"id": req_id, "ok": True, "dados": {"anterior": anterior, "atual": pan}}

        elif op == "transporte.play":
            transport.start()
            return {"id": req_id, "ok": True}

        elif op == "transporte.stop":
            transport.stop()
            return {"id": req_id, "ok": True}

        else:
            return {"id": req_id, "ok": False, "erro": f"Operação não permitida ou fora da allowlist: {op}"}

    except Exception as e:
        return {"id": req.get("id", "desconhecido"), "ok": False, "erro": str(e)}

def OnSysEx(msg):
    """Callback disparado pelo FL Studio ao receber dados SysEx."""
    if len(msg) < 3 or msg[1] != MANUFACTURER_ID:
        return

    payload_bytes = msg[2:-1] # descarta cabeçalho e 0xF7
    try:
        texto = bytes(payload_bytes).decode("ascii")
        resposta = processar_requisicao(texto)
        resp_json = json.dumps(resposta)
        
        # Enviar resposta de volta pelo dispositivo
        if FL_STUDIO_ENV:
            resp_bytes = bytearray([0xF0, MANUFACTURER_ID]) + bytearray(resp_json.encode("ascii")) + bytearray([0xF7])
            device.sendSysexMessage(resp_bytes)
    except Exception as err:
        print(f"[fl_agent_music Bridge] Erro ao decodificar SysEx: {err}")
