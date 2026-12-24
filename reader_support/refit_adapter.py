"""Score selected public refits using the candidate scorer and its original arithmetic."""
import hashlib
import json
import math
import os
import sys
from pathlib import Path

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def parameters(fits):
    if set(fits) != {'4', '8', '16'}:
        raise ValueError('incomplete horizons')
    selected = {}
    for h, fit in fits.items():
        grid = fit['grid']
        if [row['C'] for row in grid] != [0.1, 1.0]:
            raise ValueError('unexpected validation grid')
        if any(not math.isfinite(row['validation_loss']) for row in grid):
            raise ValueError('nonfinite validation loss')
        best = min(grid, key=lambda row: (row['validation_loss'], row['C']))
        coef = best['coef']
        if best != fit['selected'] or len(coef) != 7 or not all(map(math.isfinite, coef)):
            raise ValueError('invalid selected fit')
        selected[h] = {'coef': coef}
    return selected

def score(fit_path, expected_fit, scorer, expected_source, destination, cache=None):
    if digest(fit_path) != expected_fit or digest(scorer) != expected_source:
        raise ValueError('input provenance mismatch')
    if destination.exists() or 'GUARDED_MODELS' in os.environ or Path('/models.json').exists():
        raise ValueError('scoring requires fresh output and an isolated refit')
    params = parameters(json.loads(fit_path.read_text()))
    # Make only the coefficient source injectable in a separately identified in-memory copy.
    # The shipped frozen entry point and its checksum guard remain intact.
    text = scorer.read_text()
    source = "json.loads(Path(__import__('os').environ['GUARDED_MODELS']).read_text())"
    if text.count(source) != 1:
        raise ValueError('unrecognized scorer')
    sys.path.insert(0, str(scorer.parent))
    scope = {'__name__': 'refit_scorer', '__file__': str(scorer), 'refitted': params}
    exec(compile(text.replace(source, 'refitted'), str(scorer), 'exec'), scope)
    destination.mkdir()
    (destination/'public-cache').symlink_to(cache or '/cache', target_is_directory=True)
    scope['main']('replay', destination)
    (destination/'provenance.json').write_text(json.dumps(dict(
        model_origin='new public-input refit', fits_sha256=expected_fit,
        scorer_sha256=expected_source, adapter_sha256=digest(Path(__file__)),
        release_revision='37173bc96de2a615455bf9713bb90d846156af29')))

if __name__ == '__main__':
    score(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), sys.argv[4], Path(sys.argv[5]))
