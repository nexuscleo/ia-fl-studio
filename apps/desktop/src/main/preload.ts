import { contextBridge, ipcRenderer } from "electron";

contextBridge.exposeInMainWorld("flAgentMusic", {
  obterStatus: () => ipcRenderer.invoke("obter-status"),
  carregarProjeto: (nomeProjeto: string) => ipcRenderer.invoke("carregar-projeto", nomeProjeto),
  enviarMensagem: (payload: { nomeProjeto: string; mensagem: string; historico: any[] }) =>
    ipcRenderer.invoke("enviar-mensagem", payload),
  abrirPastaMidi: (nomeProjeto: string) => ipcRenderer.invoke("abrir-pasta-midi", nomeProjeto)
});
