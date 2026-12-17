import { KokoroTTS } from "kokoro-js";
import { Input, BlobSource, MP4, Output, Mp4OutputFormat, BufferTarget, EncodedPacketSink, EncodedVideoPacketSource, AudioBufferSource } from "mediabunny";
import { registerAacEncoder } from "@mediabunny/aac-encoder";

registerAacEncoder();
const names = {
 af_heart:"Heart", af_bella:"Bella", af_nicole:"Nicole", af_nova:"Nova", af_sarah:"Sarah",
 af_alloy:"Alloy", af_aoede:"Aoede", af_jessica:"Jessica", af_kore:"Kore", af_river:"River", af_sky:"Sky",
 am_adam:"Adam", am_echo:"Echo", am_eric:"Eric", am_fenrir:"Fenrir", am_liam:"Liam", am_michael:"Michael",
 am_onyx:"Onyx", am_puck:"Puck", am_santa:"Santa", bf_alice:"Alice", bf_emma:"Emma", bf_isabella:"Isabella",
 bf_lily:"Lily", bm_daniel:"Daniel", bm_fable:"Fable", bm_george:"George", bm_lewis:"Lewis",
};
const el = (id) => document.getElementById(id);
for (const [id, name] of Object.entries(names)) {
 const description = id[0] === "a" ? "US" : "UK";
 for (const target of ["voice", "opening"]) el(target).add(new Option(`${name} · ${description}`, id));
}
el("voice").value = "af_bella";
let loaded;
const load = () => loaded ??= KokoroTTS.from_pretrained("onnx-community/Kokoro-82M-v1.0-ONNX", {
 dtype:"q8", device:"wasm",
}).catch((error) => { loaded = undefined; throw error; });
const tell = (message) => { el("status").textContent = message; };
const toSeconds = (value) => {
 const [h,m,s] = value.replace(",",".").split(":").map(Number);
 return h * 3600 + m * 60 + s;
};
function parseSrt(source, duration) {
 const blocks = source.replace(/\r/g, "").replace(/^\uFEFF/, "").trim().split(/\n\s*\n/);
 let previous = 0;
 return blocks.map((block, i) => {
   const lines = block.split("\n");
   const index = lines.findIndex(line => line.includes("-->"));
   const match = lines[index]?.match(/^(\d\d:\d\d:\d\d[,.]\d{3})\s+-->\s+(\d\d:\d\d:\d\d[,.]\d{3})/);
   const text = lines.slice(index+1).join(" ").replace(/<[^>]*>/g,"").trim();
   if (!match || !text) throw new Error(`Cue ${i+1} needs a time range and narration text.`);
   const start = toSeconds(match[1]), end = toSeconds(match[2]);
   if (start < previous || start >= end || end > duration + .10) throw new Error(`Cue ${i+1} overlaps another cue or falls outside the video.`);
   previous = end;
   return {start,end:Math.min(end,duration),text};
 });
}
function trim(audio) {
 let first = audio.findIndex(x => Math.abs(x)>.003);
 if (first < 0) throw new Error("The voice returned empty audio.");
 let last=audio.length-1;
 while (Math.abs(audio[last])<=.003) last--;
 return audio.subarray(Math.max(0,first-160),Math.min(audio.length,last+400));
}
async function narrate(model, cues, duration, voice, opening) {
 cues = cues.filter(cue => cue.start < duration);
 const rate=24000;
 const buffer=new AudioBuffer({length:Math.ceil(duration*rate),sampleRate:rate,numberOfChannels:1});
 const timeline=buffer.getChannelData(0);
 for (const [i,cue] of cues.entries()) {
   tell(`Rendering narration ${i+1} of ${cues.length}…`);
   const selected=(i===0 && opening) || voice;
   const spoken=cue.text.replaceAll("re:Invent","reinvent").replace(/\bEKS\b/g,"E K S").replace(/\b2 a\.m\./gi,"two A M");
   let take=trim((await model.generate(spoken,{voice:selected,speed:.95})).audio);
   const budget=Math.floor((cue.end-cue.start)*rate);
   if(take.length>budget) {
     const speed=1.02*take.length/budget*.95;
     if(speed>1.30) throw new Error(`Cue ${i+1} is too long for its time window. Shorten the line or extend its time range.`);
     take=trim((await model.generate(spoken,{voice:selected,speed})).audio);
     if(take.length>budget) throw new Error(`Cue ${i+1} still exceeds its time window. Shorten the line slightly.`);
   }
   const start=Math.round(cue.start*rate);
   timeline.set(take.subarray(0,timeline.length-start),start);
 }
 return buffer;
}
async function narrateScript(model, text, duration, voice, opening, sampleOnly) {
 const rate=24000;
 const lines=text.trim().split(/\n+/).flatMap(line=>line.trim().split(/(?<=[.!?])\s+(?=[A-Z“"])/)).map(line=>line.trim()).filter(Boolean);
 if (!lines.length) throw new Error("Paste the narration script.");
 const clips=[];
 let renderedSeconds=0;
 for (const [i,line] of lines.entries()) {
   tell(`Rendering narration ${i+1} of ${lines.length}…`);
   const selected=(i===0 && opening) || voice;
   const take=await model.generate(line.replaceAll("re:Invent","reinvent"),{voice:selected,speed:.95});
   const clip=trim(take.audio);
   clips.push(clip);
   renderedSeconds+=clip.length/rate+.22;
   if (sampleOnly && renderedSeconds>=duration) break;
 }
 const gap=.22, lead=.10;
 const required=lead+clips.reduce((sum,clip)=>sum+clip.length/rate,0)+gap*(clips.length-1);
 if (!sampleOnly && required>duration) throw new Error(`This script needs about ${required.toFixed(1)} seconds. Shorten it to fit the ${duration.toFixed(1)}-second video, or use timed SRT cues.`);
 const buffer=new AudioBuffer({length:Math.ceil(duration*rate),sampleRate:rate,numberOfChannels:1});
 const channel=buffer.getChannelData(0);
 let offset=Math.round(lead*rate);
 for(const clip of clips) {
   if (offset>=channel.length) break;
   channel.set(clip.subarray(0,channel.length-offset),offset);
   offset+=clip.length+Math.round(gap*rate);
 }
 return buffer;
}
async function mux(track, audio, sampleOnly) {
 const codec=await track.getCodec();
 const decoderConfig=await track.getDecoderConfig();
 if (!codec || !decoderConfig) throw new Error("This MP4 has no supported video track.");
 const output=new Output({format:new Mp4OutputFormat({fastStart:"in-memory"}),target:new BufferTarget()});
 const video=new EncodedVideoPacketSource(codec);
 const voice=new AudioBufferSource({codec:"aac",bitrate:128000});
 output.addVideoTrack(video,{rotation:await track.getRotation()});
 output.addAudioTrack(voice);
 await output.start();
 const copy=async()=>{
   let first=true;
   for await (const packet of new EncodedPacketSink(track).packets()) {
     if (sampleOnly && packet.timestamp>=audio.duration && packet.type==="key") break;
     if (sampleOnly && packet.timestamp>=audio.duration+.25) break;
     if (sampleOnly && packet.timestamp<audio.duration && packet.timestamp+packet.duration>audio.duration) {
       await video.add(packet.clone({duration:audio.duration-packet.timestamp}),first?{decoderConfig}:undefined);
     } else {
       await video.add(packet,first?{decoderConfig}:undefined);
     }
     first=false;
   }
   video.close();
 };
 await Promise.all([copy(),voice.add(audio).then(()=>voice.close())]);
 await output.finalize();
 return new Blob([output.target.buffer],{type:"video/mp4"});
}
let busy=false, videoUrl, sampleUrl;
async function run(job) {
 if(busy)return;
 busy=true;
 const buttons=document.querySelectorAll("button");
 buttons.forEach(button=>button.disabled=true);
 try { await job(); }
 catch(error) { tell(error.message || String(error)); }
 finally { busy=false; buttons.forEach(button=>button.disabled=false); }
}
el("video").addEventListener("change",async()=>{
 const file=el("video").files[0];
 el("quick-preview").hidden=true;
 if(!file)return;
 const input=new Input({source:new BlobSource(file),formats:[MP4]});
 try {
   const track=await input.getPrimaryVideoTrack();
   if(track && file===el("video").files[0]) el("quick-preview").hidden=(await track.computeDuration())<=30;
 } catch {
   // Export reports errors for unsupported input.
 } finally { input.dispose(); }
});
el("dub").addEventListener("submit", e=>{
 e.preventDefault();
 const sampleOnly=e.submitter?.value==="sample";
 run(async ()=>{
   const file=el("video").files[0];
   const srt=el("srt").files[0];
   const text=srt?await srt.text():el("cues").value;
   if (!text.trim()) throw new Error("Add the English SRT or paste a narration script.");
   const input=new Input({source:new BlobSource(file),formats:[MP4]});
   try {
     const track=await input.getPrimaryVideoTrack();
     if(!track)throw new Error("Select an MP4 with a video track.");
     const duration=await track.computeDuration();
     const cues=text.includes("-->") ? parseSrt(text,duration) : null;
     const renderDuration=sampleOnly?Math.min(duration,10):duration;
     tell("Loading the Kokoro voice model…");
     const model=await load();
     const audio=cues ? await narrate(model,cues,renderDuration,el("voice").value,el("opening").value) : await narrateScript(model,text,renderDuration,el("voice").value,el("opening").value,sampleOnly);
     tell("Adding the narration to the MP4…");
     const result=await mux(track,audio,sampleOnly);
     if(videoUrl)URL.revokeObjectURL(videoUrl);
     videoUrl=URL.createObjectURL(result);
     const player=document.createElement("video");
     player.controls=true;
     player.playsInline=true;
     player.src=videoUrl;
     if(sampleOnly) player.addEventListener("timeupdate",()=>{if(player.currentTime>=10)player.pause();});
     const link=document.createElement("a");
     link.className="download";
     link.href=videoUrl;
     link.download=file.name.replace(/\.mp4$/i,"")+(sampleOnly?"-10s-preview.mp4":"-narrated.mp4");
     link.textContent=sampleOnly?"Download 10-second preview":"Download narrated MP4";
     el("result").replaceChildren(player,link);
     tell(sampleOnly?"Your 10-second preview is ready.":"Your MP4 is ready.");
   } finally { input.dispose(); }
 });
});
el("audition").addEventListener("click",()=>run(async()=>{
 tell("Generating a voice sample…");
 const model=await load();
 const sample=await model.generate("The window is open. A light breeze moves through the room.",{voice:el("voice").value,speed:.95});
 if(sampleUrl)URL.revokeObjectURL(sampleUrl);
 sampleUrl=URL.createObjectURL(sample.toBlob());
 el("sample").src=sampleUrl;
 el("sample").hidden=false;
 tell("Sample ready.");
 await el("sample").play().catch(()=>{});
}));
