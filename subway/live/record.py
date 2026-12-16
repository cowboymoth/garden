# Live MTA subway feed recorder: every 30 s saves every GTFS-realtime feed (raw protobuf, gzipped) so a shadow run
# can use exactly what a runner's app showed at each moment. Service alerts every 5 min. Runs until killed.
import urllib.request, gzip, time, os, datetime, concurrent.futures as cf
B = 'https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/'
FEEDS = ['nyct%2Fgtfs', 'nyct%2Fgtfs-ace', 'nyct%2Fgtfs-bdfm', 'nyct%2Fgtfs-g', 'nyct%2Fgtfs-jz', 'nyct%2Fgtfs-nqrw', 'nyct%2Fgtfs-l', 'nyct%2Fgtfs-si']
OUT = '/Users/arakelian/Desktop/garden/subway/live/raw'
def get(f):
    import subprocess  # curl: python's bundled certificates fail on this machine
    r = subprocess.run(['curl', '-sf', '-m', '20', '-A', 'feed-recorder', B + f], capture_output=True)
    return f, (r.stdout if r.returncode == 0 and r.stdout else None)
n = 0
while True:
    t0 = time.time(); now = datetime.datetime.now()
    d = f'{OUT}/{now:%Y%m%d}'; os.makedirs(d, exist_ok=True)
    feeds = FEEDS + (['camsys%2Fsubway-alerts'] if n % 10 == 0 else [])
    ok = 0
    with cf.ThreadPoolExecutor(9) as ex:
        for f, b in ex.map(get, feeds):
            if b:
                ok += 1
                with gzip.open(f'{d}/{now:%H%M%S}_{f.split("%2F")[1]}.pb.gz', 'wb') as fh: fh.write(b)
    with open(f'{OUT}/status.txt', 'w') as fh: fh.write(f'{now:%Y-%m-%d %H:%M:%S} ok {ok}/{len(feeds)} polls {n+1}\n')
    n += 1
    time.sleep(max(1, 30 - (time.time() - t0)))
