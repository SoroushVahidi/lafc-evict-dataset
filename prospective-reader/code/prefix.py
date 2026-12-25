"""Verify a finite projection of an upstream compressed prefix. Python 3 and libzstd."""
import argparse
import csv
import ctypes as ct
import ctypes.util
import hashlib
import io
import itertools
import json
from pathlib import Path
import zlib

EXPECTED = {
    'cloudphysics': '4cf600e62c178274000f169155f86fa69a40cadcde1eeec6b0e68633581933d7',
    'metacdn': '841979954e8b98f6c1d7e1acae6b40755f4d0e631eba7d2163df3eecf43f8f79',
    'metakv': '4cea56929c06ad4af582773987fe715ff1a007354934adc542c4f9b3854a801b',
    'wiki2018': '9596c4bd63383ba9b2acfd7f409b03b0df48d3369c5da16e5e103ce3c407e6df',
}

class Buffer(ct.Structure):
    _fields_ = [('data', ct.c_void_p), ('size', ct.c_size_t), ('pos', ct.c_size_t)]

def chunks(source, wiki):
    if wiki:
        decoder = zlib.decompressobj(31)
        while block := source.read(32768):
            yield decoder.decompress(block)
        return
    lib = ct.CDLL(ctypes.util.find_library('zstd'))
    signature = {
        'ZSTD_createDStream': (ct.c_void_p, []),
        'ZSTD_initDStream': (ct.c_size_t, [ct.c_void_p]),
        'ZSTD_decompressStream': (ct.c_size_t, [ct.c_void_p, ct.POINTER(Buffer), ct.POINTER(Buffer)]),
        'ZSTD_freeDStream': (ct.c_size_t, [ct.c_void_p]),
        'ZSTD_isError': (ct.c_uint, [ct.c_size_t]),
    }
    for name, (result, args) in signature.items():
        method = getattr(lib, name)
        method.restype, method.argtypes = result, args
    decoder = lib.ZSTD_createDStream()
    try:
        if not decoder or lib.ZSTD_isError(lib.ZSTD_initDStream(decoder)):
            raise RuntimeError('zstd initialization')
        while block := source.read(32768):
            stored = ct.create_string_buffer(block)
            src = Buffer(ct.addressof(stored), len(block), 0)
            while src.pos < src.size:
                target = ct.create_string_buffer(131072)
                dest = Buffer(ct.addressof(target), len(target), 0)
                ret = lib.ZSTD_decompressStream(decoder, ct.byref(dest), ct.byref(src))
                if lib.ZSTD_isError(ret):
                    raise ValueError('invalid compressed stream')
                yield target.raw[:dest.pos]
    finally:
        lib.ZSTD_freeDStream(decoder)

def lines(blocks):
    tail = b''
    for block in blocks:
        parts = (tail + block).split(b'\n')
        tail = parts.pop()
        yield from (p + b'\n' for p in parts)

def projection(family, stream):
    iterator = lines(chunks(stream, family == 'wiki2018'))
    if family == 'wiki2018':
        yield b'object_id,timestamp,size,cost\r\n'
        row = io.StringIO(newline='')
        writer = csv.writer(row)
        for line in iterator:
            fields = line.rstrip(b'\n').split(b' ')
            if len(fields) < 4 or fields[0] != b'en':
                continue
            try:
                int(fields[-1])
                int(fields[-2])
            except ValueError:
                continue
            title = b' '.join(fields[1:-2])
            if title:
                writer.writerow(['en:' + title.decode('utf8'), '', '', '1.0'])
                yield row.getvalue().encode()
                row.seek(0)
                row.truncate()
    else:
        header = b'idx,command,lbn,length,timestamp\n'
        if family != 'cloudphysics':
            header = next(iterator)
            if family == 'metacdn':
                if header.count(b',OpType,') != 1:
                    raise ValueError('unexpected CDN source header')
                header = header.replace(b',OpType,', b',op_type,')
        yield header
        yield from iterator

def verify(family, prefix, retained=None):
    n = 100001 if family in ('cloudphysics','wiki2018') else 100000
    digest = hashlib.sha256()
    different = first_half = 0
    earliest = None
    with prefix.open('rb') as f:
        held = retained.open('rb') if retained else None
        try:
            count = 0
            for count, row in enumerate(itertools.islice(projection(family, f), n),1):
                digest.update(row)
                if held:
                    expected = held.readline()
                    if not expected:
                        raise ValueError('short retained file')
                    if expected != row:
                        different += 1
                        if earliest is None:
                            earliest = count - 2
                        if 2 <= count <= 50001:
                            first_half += 1
            if held and held.read(1):
                raise ValueError('long retained file')
        finally:
            if held:
                held.close()
    if count != n or digest.hexdigest() != EXPECTED[family]:
        raise ValueError((family,count,digest.hexdigest()))
    return dict(family=family,data_rows=n-1,projected_sha256=digest.hexdigest(),
                differing_records=different if retained else None,
                differing_first_50000=first_half if retained else None,
                first_difference_zero_based=earliest)

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('family',choices=('cloudphysics','metacdn','metakv'))
    cli.add_argument('compressed_prefix',type=Path)
    cli.add_argument('--retained',type=Path)
    cli.add_argument('--write-head',type=Path,help='Create verified head in a new file')
    args=cli.parse_args()
    result=verify(args.family,args.compressed_prefix,args.retained)
    if args.write_head:
        import tempfile
        import os
        with args.compressed_prefix.open('rb') as src, tempfile.NamedTemporaryFile(dir=args.write_head.parent) as tmp:
            count = result['data_rows'] + 1
            h=hashlib.sha256()
            for row in itertools.islice(projection(args.family,src), count):
                h.update(row)
                tmp.write(row)
            tmp.flush()
            if h.hexdigest()!=EXPECTED[args.family]:
                raise ValueError('source changed')
            os.link(tmp.name,args.write_head)
    print(json.dumps(result,indent=2))
