import json,sys
R={o['idx']:o for o in json.load(open('requests.json'))}; M=json.load(open('media.json'))
ids=[int(x) for x in sys.argv[1:]]
print(json.dumps([dict(index=i,params=dict(model='nano_banana_3',resolution='2k',aspect_ratio=R[i]['aspect'],medias=[dict(value=M[str(i)],role='image_references')],prompt=R[i]['prompt'])) for i in ids],ensure_ascii=False))
