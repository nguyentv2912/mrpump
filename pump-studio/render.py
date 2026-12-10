"""Isolated App Pump DEMO renderer. No trading or publishing integrations."""
import json, math, os, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ.get('PUMP_OUTPUT', 'pump-output'))
OUT.mkdir(parents=True, exist_ok=True)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
W, H, FPS, RATE = 1080, 1920, 30, 44100
INK, PAPER, GREEN, CYAN, GOLD = '#0b1915', '#f6faf8', '#38d98b', '#58d9e3', '#f5d376'

def read_config():
    data = json.loads(os.environ.get('PUMP_CONFIG', '{}'))
    scenes = data.get('scenes', [])
    if len(scenes) != 6 or [s.get('id') for s in scenes] != list(range(1, 7)):
        raise ValueError('Six ordered scenes required')
    for s in scenes:
        if not isinstance(s['duration'], (int, float)) or not 1 <= s['duration'] <= 30:
            raise ValueError('Invalid scene duration')
        if not isinstance(s['caption'], str) or len(s['caption']) > 60:
            raise ValueError('Invalid scene caption')
    if not 29 <= sum(s['duration'] for s in scenes) <= 30:
        raise ValueError('29–30 second timeline required')
    profit = data.get('demo')
    if profit is not None and (not isinstance(profit, (int, float)) or not 5000 <= profit <= 20000):
        raise ValueError('Invalid DEMO amount')
    if data.get('capitalSol') != 10 or data.get('disclosure') != 'DEMO — NOT REAL PROFIT':
        raise ValueError('DEMO disclosure and scenario capital required')
    return data

def font(size, bold=False): return ImageFont.truetype(BOLD if bold else FONT, size)
def center(draw, text, y, size=42, fill=PAPER, bold=False):
    f=font(size,bold)
    while draw.textbbox((0,0),text,font=f)[2] > W-100 and size>16:
        size-=2;f=font(size,bold)
    draw.text((W/2,y),text,font=f,fill=fill,anchor='mt')
def wrapped(draw,text,y,size=36):
    words=text.split();line='';lines=[];f=font(size)
    for word in words:
        test=(line+' '+word).strip()
        if draw.textlength(test,font=f)>W-140 and line: lines.append(line);line=word
        else:line=test
    if line:lines.append(line)
    for i,line in enumerate(lines[:3]):center(draw,line,y+i*(size+12),size)


def backgrounds(data):
    avatar=Image.open(ROOT/'avatar.jpg').convert('RGB').resize((360,360))
    result=[]
    for s in data['scenes']:
        im=Image.new('RGB',(W,H),INK);d=ImageDraw.Draw(im)
        center(d,data.get('brand','App Pump'),70,64,GREEN,True)
        d.rounded_rectangle((70,180,W-70,272),radius=12,fill=GOLD)
        center(d,'DEMO · KHÔNG PHẢI GIAO DỊCH THẬT',198,32,INK,True)
        if s['id']==5 and data['demo'] is not None:
            im.paste(avatar,(360,360));center(d,'CHỐT PROFIT',805,68,PAPER,True)
            center(d,'LỢI NHUẬN MÔ PHỎNG',900,35,GOLD,True)
            center(d,'Vốn kịch bản: 10 SOL',1210,42)
            center(d,'Không phải số dư ví · PNL UNVERIFIED',1285,30,GOLD)
        else:
            center(d,['SOLANA · MARKET SNAPSHOT','AGENTS · DEMO','DỮ LIỆU THỊ TRƯỜNG','MULTI-AGENT · DEMO','PORTFOLIO · DEMO','APP PUMP'][s['id']-1],380,46,CYAN,True)
            market=data.get('market')
            if market:
                center(d,market['name'],525,54,PAPER,True)
                center(d,'Giá thị trường: $'+str(market.get('price') if market.get('price') is not None else '—'),635,38)
                center(d,'24h: '+str(market.get('change') if market.get('change') is not None else '—')+'%',715,38,CYAN)
                center(d,'GeckoTerminal · '+market['fetchedAt'],790,24)
            else:center(d,'Chưa chọn dữ liệu thị trường',550,38)
            d.rounded_rectangle((80,900,1000,1220),radius=12,outline=GREEN,width=3)
            center(d,'PNL UNVERIFIED',965,48,GOLD,True)
            center(d,'Không có giao dịch đã xác minh',1060,35)
            if s['id']==6:im.paste(avatar,(360,930))
        if data.get('overlay',True):wrapped(d,s['caption'],1480)
        center(d,'DEMO — NOT REAL PROFIT',1750,38,GOLD,True)
        center(d,'Không phải kết quả giao dịch thật',1810,30)
        result.append(im)
    return result


def audio(data,duration,close):
    n=round(duration*RATE);samples=np.zeros(n,dtype=np.float64)
    def tone(start,length,freq,level,kind):
        idx=round(start*RATE);count=min(round(length*RATE),n-idx)
        if count<=0:return
        t=np.arange(count)/RATE
        if kind=='kick':phase=2*np.pi*(45*t+105*(1-np.exp(-t*24))/24)
        else:phase=2*np.pi*freq*t
        signal=np.sin(phase)
        if kind=='bass':signal=2*((freq*t)%1)-1
        env=np.exp(-t/max(.025,length/5))
        samples[idx:idx+count]+=level*signal*env
    if data.get('audioEnabled',True) and data.get('dj',True):
        for beat in range(math.ceil(duration/(60/140))):
            t=beat*60/140;tone(t,.21,150,.18,'kick');tone(t,.16,[110,165,146,220][beat%4],.025,'bass')
        if data['demo'] is not None:
            for i in range(3):tone(close+i*.12,.41,440*(i+1),.06,'profit')
    pcm=(np.clip(samples,-.95,.95)*32767).astype('<i2')
    with wave.open(str(OUT/'mix.wav'),'wb') as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(RATE);f.writeframes(pcm.tobytes())


def main():
    data=read_config();duration=sum(s['duration'] for s in data['scenes']);close=sum(s['duration'] for s in data['scenes'][:4]);bases=backgrounds(data)
    audio(data,duration,close)
    cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-i',str(OUT/'mix.wav'),'-c:v','libx264','-preset','veryfast','-crf','22','-threads','2','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-t',str(duration),str(OUT/'app-pump-demo.mp4')]
    process=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    if process.stdin is None:raise RuntimeError('FFmpeg pipe missing')
    starts=np.cumsum([0]+[s['duration'] for s in data['scenes']])
    try:
        for frame in range(round(duration*FPS)):
            time=frame/FPS;index=min(5,int(np.searchsorted(starts,time,side='right')-1));im=bases[index].copy();d=ImageDraw.Draw(im)
            if index==4 and data['demo'] is not None:
                pulse=(time-close)%(60/140)<(60/140)/2
                center(d,f"${data['demo']:,.0f}",1010,132 if pulse else 120,GREEN,True)
                if pulse:d.rectangle((25,295,W-25,H-160),outline=GREEN,width=8)
            # Short fade on scene boundaries, while disclosure remains burned in.
            elapsed=time-starts[index];transition=data['scenes'][index].get('transition','Cut')
            if transition!='Cut' and elapsed<.25:
                im=Image.blend(Image.new('RGB',im.size,INK),im,max(.35,elapsed/.25))
                center(ImageDraw.Draw(im),'DEMO — NOT REAL PROFIT',1750,38,GOLD,True)
            process.stdin.write(im.tobytes())
        process.stdin.close()
        if process.wait()!=0:raise RuntimeError('FFmpeg failed')
    except BaseException:
        process.kill();process.wait();raise
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(OUT/'app-pump-demo.mp4')]))
    video=next(s for s in probe['streams'] if s['codec_type']=='video');sound=next(s for s in probe['streams'] if s['codec_type']=='audio')
    if (video['width'],video['height'],video['r_frame_rate'])!=(1080,1920,'30/1') or sound['codec_name']!='aac' or abs(float(probe['format']['duration'])-duration)>.1:
        raise RuntimeError('MP4 verification failed')
    report={'version':1,'demo':True,'disclosure':'DEMO — NOT REAL PROFIT','width':1080,'height':1920,'fps':30,'duration':duration,'audio':'aac','bpm':140,'profitStart':close,'noPublishing':True}
    (OUT/'verification.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
if __name__=='__main__':main()
