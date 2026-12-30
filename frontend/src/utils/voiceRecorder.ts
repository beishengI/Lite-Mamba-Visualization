// 浏览器端实时语音输入：麦克风 → 16kHz PCM 分帧 → WebSocket → 后端流式 ASR
// 兼容：Chrome / Edge（localhost 或 https 下可用麦克风）

export interface StreamingVoiceCallbacks {
  /** 实时中间结果（累积文本，边说边更新） */
  onPartial: (text: string) => void;
  /** 识别结束的最终文本 */
  onDone: (text: string) => void;
  /** 识别/连接错误 */
  onError: (message: string) => void;
}

export interface StreamingVoiceSession {
  /** 停止录音并等待最终结果（Promise resolve 最终文本） */
  stop: () => Promise<string>;
  /** 取消录音（不等待结果） */
  cancel: () => void;
}

export function isVoiceInputSupported(): boolean {
  if (typeof window === "undefined" || typeof navigator === "undefined") return false;
  const hasCtx = !!(window.AudioContext || (window as any).webkitAudioContext);
  return hasCtx && !!navigator.mediaDevices?.getUserMedia && typeof WebSocket !== "undefined";
}

/** 浮点 PCM 降采样到 16kHz 并转 16-bit 小端 PCM */
function toPcm16k(input: Float32Array, ratio: number): Int16Array {
  const outLen = Math.max(1, Math.floor(input.length / ratio));
  const pcm = new Int16Array(outLen);
  for (let i = 0; i < outLen; i++) {
    const start = Math.floor(i * ratio);
    const end = Math.min(input.length, Math.max(start + 1, Math.floor((i + 1) * ratio)));
    let sum = 0;
    for (let j = start; j < end; j++) sum += input[j];
    let s = sum / (end - start);
    s = Math.max(-1, Math.min(1, s));
    pcm[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
  }
  return pcm;
}

/** 开启实时语音识别会话（请求麦克风并建立 WebSocket） */
export async function startStreamingVoice(
  callbacks: StreamingVoiceCallbacks
): Promise<StreamingVoiceSession> {
  if (!isVoiceInputSupported()) {
    throw new Error("当前浏览器不支持麦克风录音，请使用 Chrome / Edge 并允许麦克风权限");
  }

  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${window.location.host}/api/ai/asr/stream`);
  ws.binaryType = "arraybuffer";

  let processorRef: ScriptProcessorNode | null = null;
  let sourceRef: MediaStreamAudioSourceNode | null = null;
  let streamRef: MediaStream | null = null;
  let ctxRef: AudioContext | null = null;
  let finalText = "";
  let done = false;
  let cancelled = false;
  let resolveDone: ((text: string) => void) | null = null;

  const micCleanup = () => {
    try { processorRef?.disconnect(); } catch { /* noop */ }
    try { sourceRef?.disconnect(); } catch { /* noop */ }
    streamRef?.getTracks().forEach((t) => t.stop());
    streamRef = null;
    try { ctxRef?.close(); } catch { /* noop */ }
    ctxRef = null;
  };

  const finish = (text?: string) => {
    if (done) return;
    done = true;
    if (typeof text === "string") finalText = text;
    micCleanup();
    try { ws.close(); } catch { /* noop */ }
    const resolve = resolveDone;
    resolveDone = null;
    resolve?.(finalText);
  };

  // 1) 等 WebSocket 连上（带 5s 超时）
  await new Promise<void>((resolve, reject) => {
    const timer = window.setTimeout(() => reject(new Error("连接实时语音服务超时")), 5000);
    ws.onopen = () => {
      window.clearTimeout(timer);
      resolve();
    };
    ws.onerror = () => {
      window.clearTimeout(timer);
      reject(new Error("无法连接实时语音服务，请检查后端是否启动"));
    };
  }).catch((e) => {
    try { ws.close(); } catch { /* noop */ }
    throw e;
  });

  ws.onmessage = (ev: MessageEvent) => {
    let msg: any;
    try {
      msg = JSON.parse(typeof ev.data === "string" ? ev.data : String(ev.data));
    } catch {
      return;
    }
    if (msg.type === "partial") {
      callbacks.onPartial(String(msg.text || ""));
    } else if (msg.type === "done") {
      const text = String(msg.text || "");
      callbacks.onDone(text);
      finish(text);
    } else if (msg.type === "error") {
      callbacks.onError(String(msg.message || "实时识别失败"));
      finish();
    }
  };
  ws.onclose = () => {
    if (!done && !cancelled) {
      callbacks.onError("实时识别连接中断");
      finish();
    }
  };

  // 2) 采集麦克风 → 16k PCM 帧发送
  let stream: MediaStream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
    });
  } catch (e: any) {
    try { ws.close(); } catch { /* noop */ }
    throw new Error(e?.message || "无法获取麦克风权限");
  }
  streamRef = stream;
  const Ctx: typeof AudioContext = (window as any).AudioContext || (window as any).webkitAudioContext;
  let ctx: AudioContext;
  try {
    ctx = new Ctx({ sampleRate: 16000 });
  } catch {
    ctx = new Ctx();
  }
  ctxRef = ctx;
  if (ctx.state === "suspended") await ctx.resume().catch(() => {});
  const ratio = ctx.sampleRate / 16000;
  const source = ctx.createMediaStreamSource(stream);
  sourceRef = source;
  const processor = ctx.createScriptProcessor(4096, 1, 1);
  processorRef = processor;
  processor.onaudioprocess = (e: AudioProcessingEvent) => {
    if (done || ws.readyState !== WebSocket.OPEN) return;
    const pcm = toPcm16k(e.inputBuffer.getChannelData(0), ratio);
    try { ws.send(pcm.buffer as ArrayBuffer); } catch { /* noop */ }
  };
  source.connect(processor);
  processor.connect(ctx.destination);

  return {
    stop: () => {
      return new Promise<string>((resolve) => {
        resolveDone = resolve;
        micCleanup();
        try {
          if (ws.readyState === WebSocket.OPEN) ws.send("stop");
          else finish(finalText);
        } catch {
          finish(finalText);
        }
        // 上游收尾兜底超时
        window.setTimeout(() => finish(finalText), 5000);
      });
    },
    cancel: () => {
      cancelled = true;
      done = true;
      micCleanup();
      try { ws.close(); } catch { /* noop */ }
      resolveDone = null;
    },
  };
}
