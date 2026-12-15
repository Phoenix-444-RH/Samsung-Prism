"""Independent HTTP health monitor; run OUTSIDE Render. No credentials needed."""
import argparse
import json
import logging
import time
from urllib.request import Request, urlopen
from urllib.parse import urlsplit


def health_url(base):
    parsed = urlsplit(base)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ('', '/', '/healthz'):
        raise ValueError('Provide the HTTPS service root or /healthz URL, without credentials.')
    return f'{parsed.scheme}://{parsed.netloc}/healthz'


def probe(url, timeout=90):
    request = Request(url, headers={'User-Agent': 'PRISM-Memory-Health-Monitor/1.0', 'Accept': 'application/json'})
    with urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f'HTTP {response.status}')
        data = json.loads(response.read(16384))
        if data.get('status') != 'ok':
            raise RuntimeError('Service reported unhealthy')
        return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url', help='Actual deployed HTTPS root URL')
    parser.add_argument('--interval', type=int, default=300, help='Seconds between successful probes')
    parser.add_argument('--once', action='store_true', help='Run one probe and exit')
    args = parser.parse_args()
    if not 60 <= args.interval <= 840:
        parser.error('Use an interval of 60 to 840 seconds.')
    try:
        url = health_url(args.url)
    except ValueError as e:
        parser.error(str(e))
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    failures = 0
    try:
        while True:
            try:
                probe(url)
                failures = 0
                logging.info('Health OK')
                delay = args.interval
                if args.once:
                    return 0
            except Exception as error:
                failures += 1
                logging.warning('Probe failed (%s); Render handles process restarts: %s', failures, error)
                if args.once:
                    return 1
                # Avoid aggressive retry storms. A new request can wake a sleeping instance.
                delay = min(args.interval, 30 * 2 ** min(failures - 1, 4))
            time.sleep(delay)
    except KeyboardInterrupt:
        return 0


if __name__ == '__main__':
    raise SystemExit(main())
