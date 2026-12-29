"""Rallycut media tools. All decisions about points come from visual review."""
import sys,subprocess as sp,json,re,math,datetime,tempfile,shutil,os,argparse
from pathlib import Path
def tool(name):
    exe=shutil.which(name)
    for folder in (Path(sys.executable).parent, Path('/opt/homebrew/bin'), Path('/usr/local/bin'), Path('/opt/miniconda3/envs/video-editing/bin'), Path.home()/'miniconda3/envs/video-editing/bin'):
        if not exe:exe=shutil.which(name,path=str(folder))
    if not exe:raise SystemExit('Missing '+name+' on PATH')
    return Path(exe)
FF=tool('ffmpeg')
PROBE=tool('ffprobe')
active=set()
def probe(p):
    try:
        data=json.loads(sp.check_output([PROBE,'-v','error','-show_entries','format=duration:stream=codec_type,codec_name,width,height,color_transfer,color_primaries,color_space,pix_fmt,duration:stream_side_data=rotation:chapter=start_time,end_time','-of','json',p],stderr=sp.DEVNULL,timeout=40))
        v=next(s for s in data['streams'] if s['codec_type']=='video')
        if any(int(s.get('rotation',0))%180 for s in v.get('side_data_list',[])):
            v['height'],v['width']=v['width'],v['height']
        return dict(v,duration=float(data['format']['duration']),audio=any(s['codec_type']=='audio' for s in data['streams']),chapters=len(data.get('chapters',[])))
    except Exception as e: raise ValueError('无法读取视频，请检查文件是否在本机、格式是否有效。') from e

def check(d):
    datetime.date.fromisoformat(d['date'])
    count=4 if d['double'] else 2
    if not all(n.strip() for n in d['players'][:count]) or len(d['players'])<count:raise ValueError('请补全球员姓名')
    if d['format']=='Pro Set' and (type(d["target"])!=int or not 1<=d["target"]<=99):raise ValueError('请填写目标局数')
    if type(d["sets"])!=int or not 1<=d["sets"]<=99:raise ValueError('请填写实际盘数')
    end=0
    if not d['ranges']:raise ValueError('请指定比赛范围')
    for a,b in d['ranges']:
        if not end<=a<b<=d['meta']['duration']+.001:raise ValueError('比赛时间无效、重叠或超过视频时长')
        end=b
    end=game=0
    for c in d['clips']:
        a,b,g=c['a'],c['b'],c['g']
        if not end<=a<b or not any(l<=a<b<=r+.001 for l,r in d['ranges']):raise ValueError('片段重叠或超出比赛时间，请调整剪点')
        if not isinstance(g,int) or not game<=g<=999 or g<1:raise ValueError('局号需要按时间递增')
        end,game=b,g

def run(args,job,raw=False):
    with tempfile.TemporaryFile() as log:
        p=sp.Popen([FF,'-nostdin','-v','error','-xerror',*args],stdout=sp.PIPE,stderr=log)
        active.add(p)
        try:
            if job.get('cancel'):raise ValueError('任务已停止')
            if raw:raw(p.stdout)
            else:
                for line in p.stdout:
                    if job.get('cancel'):raise ValueError('任务已停止')
                    if line.startswith(b'out_time_us=') and line[12:].strip().isdigit():
                        job['progress']=min(.99,job['offset']+int(line[12:])/1e6/job['total'])
            if p.wait():
                log.seek(0)
                raise ValueError('任务已停止' if job.get('cancel') else '处理失败 '+log.read().decode(errors='replace')[-420:])
        finally:
            if p.poll() is None:p.kill();p.wait()
            active.discard(p)

def export(d,job):
    clips=[c for c in d['clips'] if c['on']]
    if not clips:raise ValueError('请至少选中一个片段')
    root=Path(d['output']);root.mkdir(exist_ok=True,parents=True)
    pl=[re.sub(r'[^\w.-]+','-',p.strip())[:24] or 'Player' for p in d['players']]
    name=d['date']+'_'+(('-'.join(pl[:2])+'-vs-'+'-'.join(pl[2:4])) if d['double'] else '-vs-'.join(pl[:2]))
    dest=root/(name+'.mp4');i=2
    while dest.exists():dest=root/f'{name}_v{i}.mp4';i+=1
    v=d['meta'];hdr=v.get('color_transfer') in ['arib-std-b67','smpte2084']
    opts=['-c:v','hevc_videotoolbox','-allow_sw','1','-tag:v','hvc1','-pix_fmt','p010le' if hdr or '10' in v.get('pix_fmt','') else 'nv12','-b:v',str(max(4500000,int(v['width']*v['height']*6)))]
    encoders=sp.check_output([FF,'-hide_banner','-encoders'],stderr=sp.DEVNULL)
    if os.getenv('RALLYCUT_SOFTWARE')=='1' or sys.platform!='darwin' or b'hevc_videotoolbox' not in encoders:
        if b'libx265' not in encoders:raise ValueError('Need HEVC encoder (VideoToolbox or libx265)')
        opts=['-c:v','libx265','-preset','fast','-tag:v','hvc1','-pix_fmt','yuv420p10le' if hdr or '10' in v.get('pix_fmt','') else 'yuv420p','-b:v',str(max(4500000,int(v['width']*v['height']*6)))]
    for key,flag in [('color_primaries','-color_primaries'),('color_transfer','-color_trc'),('color_space','-colorspace')]:
        if v.get(key) not in (None,'unknown','reserved'):opts.extend([flag,v[key]])
    total=sum(c['b']-c['a'] for c in clips)
    job.update(total=total,offset=0)
    if shutil.disk_usage(root).free<total*int(opts[opts.index('-b:v')+1])*.30:raise ValueError('磁盘可用空间不足')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        tmp=Path(tmp); manifest=[];meta=[';FFMETADATA1'];at=0;chapters=[]
        for i,c in enumerate(clips):
            if not i or c['g']!=clips[i-1]['g']:chapters.append([at,c['g']])
            at+=c['b']-c['a']
        for i,(start,g) in enumerate(chapters):
            stop=chapters[i+1][0] if i+1<len(chapters) else at
            meta+=['[CHAPTER]','TIMEBASE=1/1000',f'START={round(start*1000)}',f'END={round(stop*1000)}','title='+('精选片段' if len(chapters)==1 and not d.get('grouped') else (f'Game {g}' if d.get('language')=='en' else f'第 {g} 局'))]
        for i in range(0,len(clips),7):
            batch=clips[i:i+7];args=[];filters=[];tracks=''
            for k,c in enumerate(batch):
                args+=['-threads','3','-ss',str(c['a']),'-t',str(c['b']-c['a']),'-i',d['src']]
                filters.append(f'[{k}:v:0]setpts=PTS-STARTPTS[v{k}]');tracks+=f'[v{k}]'
                if v['audio']:
                    filters.append(f'[{k}:a:0]asetpts=PTS-STARTPTS[a{k}]');tracks+=f'[a{k}]'
            filters.append(tracks+f'concat=n={len(batch)}:v=1:a={int(v["audio"])}[v]'+('[a]' if v['audio'] else ''))
            part=tmp/f'{i}.mp4'
            run(args+['-filter_complex',';'.join(filters),'-map','[v]']+(['-map','[a]','-c:a','aac','-b:a','192k'] if v['audio'] else [])+opts+['-progress','pipe:1',part],job)
            job['offset']+=sum(c['b']-c['a'] for c in batch)/total
            manifest.append(f'file {part.name}')
        (tmp/'index').write_text('\n'.join(manifest)+'\n')
        (tmp/'meta').write_text('\n'.join(meta)+'\n')
        file=tmp/'final.mp4'
        run(['-f','concat','-i',tmp/'index','-f','ffmetadata','-i',tmp/'meta','-map','0:v','-map','0:a?','-map_chapters','1','-c','copy','-tag:v','hvc1','-movflags','+faststart',file],job)
        info=probe(file)
        if abs(info['duration']-total)>max(.5,len(clips)*.07) or info['chapters']!=len(chapters) or info['audio']!=v['audio'] or (hdr and info.get('color_transfer')!=v['color_transfer']):raise ValueError('导出验证未通过，请检查素材')
        if (info['width'],info['height'])!=(v['width'],v['height']):raise ValueError('Resolution mismatch')
        os.link(file,dest)
    return str(dest)

def load_plan(path):
    path=Path(path).resolve()
    d=json.loads(path.read_text())
    if d.get('confirmed') is not True:raise ValueError('必须先确认比赛信息和正式时段')
    d['src']=str((path.parent/d['src']).resolve(strict=True))
    if not Path(d['src']).is_file() or Path(d['src']).suffix.lower() not in {'.mp4','.mov','.m4v','.mkv','.avi','.webm'}:raise ValueError('Select a local video file')
    d['meta']=probe(d['src'])
    d['output']=str(path.parent/'produced')
    if d.get('double') is False and d['players'][2:]==['','']:d['players']=d['players'][:2]
    d['double']=len(d['players'])==4
    if len(d['players']) not in [2,4]:raise ValueError('需要两位或四位球员')
    if not d.get('format'):raise ValueError('请注明赛制')
    if d['format']=='Pro Set' and 'target' not in d:raise ValueError('请注明目标局数')
    d['grouped']=True
    if d.get('language') not in ['en','zh',None]: raise ValueError('Unsupported chapter language')
    for c in d['clips']:c.setdefault('on',True)
    check(d)
    return d

def sheet(d,start,end,rate):
    if not any(a<=start<end<=b for a,b in d['ranges']):raise ValueError('抽帧超出正式比赛时间')
    if not 0<rate<=30 or (end-start)*rate>300:raise ValueError('请分批抽帧，每批最多 300 帧')
    folder=Path(d['output']).parent/'review'
    if folder.is_symlink():raise ValueError('Choose a fresh review folder')
    folder.mkdir(exist_ok=True)
    prefix=f'{start:.3f}-{end:.3f}-{rate:g}-'+os.urandom(4).hex()
    vf=f'fps={rate}:round=up,scale=416:-2'
    filters=sp.check_output([FF,'-hide_banner','-filters'],stderr=sp.DEVNULL)
    if b'drawtext' in filters:
        font='fontfile=/System/Library/Fonts/Monaco.ttf:' if sys.platform=='darwin' else ''
        vf+=f",settb=AVTB,setpts=PTS+{start}/TB,drawtext={font}text='%{{pts\\:flt}}':fontsize=17:fontcolor=white:box=1:boxcolor=black@0.70:x=4:y=4"
    vf+=',tile=4x4:padding=2'
    sp.run([FF,'-nostdin','-loglevel','error','-n','-ss',str(start),'-t',str(end-start),'-i',d['src'],'-an','-vf',vf,'-fps_mode','vfr','-q:v','2',folder/(prefix+'-%03d.jpg')],check=True)
    print(folder/prefix,'page 1 starts at',start,'seconds. 16 cells/page, step',1/rate)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('command',choices=['probe','sheet','check','export'])
    parser.add_argument('path')
    parser.add_argument('times',type=float,nargs='*')
    args=parser.parse_args()
    if args.command=='probe':
        print(json.dumps(probe(Path(args.path).resolve(strict=True))))
        return
    d=load_plan(args.path)
    if args.command=='sheet':
        sheet(d,*args.times)
        return
    clips=[c for c in d['clips'] if c['on']]
    if not clips:raise ValueError('没有选中片段')
    print(len(clips),'clips;',len(set(c['g'] for c in clips)),'games;',round(sum(c['b']-c['a'] for c in clips),3),'s')
    if args.command=='export':print(export(d,{}))

if __name__=='__main__':main()
