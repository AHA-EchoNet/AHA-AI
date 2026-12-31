"""Fit a shared linear year ranker and add it to the 10.2 offline demo."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent


def digits(years):
    return np.array([list(str(int(y))) for y in years], dtype=float)


def fit():
    years = np.arange(1800, 2027)
    pool = np.setdiff1d(years, [1899, 1978, 2008])
    train = np.sort(np.random.default_rng(103).choice(pool, 150, replace=False))
    test = np.setdiff1d(years, train)
    i, j = np.triu_indices(len(train), 1)
    x = digits(train)
    weights, _, rank, _ = np.linalg.lstsq(x[i]-x[j], train[i]-train[j], rcond=None)
    assert rank == 4
    scores = digits(test) @ weights
    truth = test[:, None] - test[None, :]
    predicted = scores[:, None] - scores[None, :]
    assert np.allclose(predicted, truth, atol=1e-7, rtol=0)
    assert np.array_equal(np.sign(predicted), np.sign(truth))
    print('training pairs', len(i), 'held-out years', len(test),
          'ordered unequal pairs', np.count_nonzero(truth), 'ties', len(test))
    return weights, train, test


if __name__ == '__main__':
    base, out = map(Path, sys.argv[1:])
    weights, train, test = fit()
    html = Path(str(out)+'.html')
    subprocess.run([sys.executable, '-B', ROOT/'build102.py', base, html], check=True)
    with np.load(base, allow_pickle=False) as model:
        np.savez_compressed(Path(str(out)+'.npz'),  **{k:model[k] for k in model.files if not k.startswith("chronology_")}, chronology_weights=weights,
                            chronology_train=train, chronology_test=test)
    source = html.read_text()
    # Leave the encoded transformer bytes untouched.
    head, script = source.split('<script>', 1)
    head = head.replace('10.2', '10.3').replace('De korte svarene er modellens egne.', 'En lineær modell med fire ekstra vekter rangerer årstall fra 1800 til 2026. Programmet tolker sammenligningsspørsmål, kontrollerer rangeringen og formulerer disse svarene.')
    start = script.index('  const [early,late]')
    end = script.index('function switchMode', start)
    script = script[:start] + '  timeButtons();\n}\n' + script[end:]
    script = script.replace('Spør om byen og åpningsåret. Sammenlign svaret med kildeteksten.',
                            'Hvilket bygg åpnet først? Prøv «Og sist?» eller spør om byen.')
    addition = (ROOT/'time103.js').read_text().replace('WEIGHTS103', json.dumps(weights.tolist()))
    html.write_text(head + '<script>' + script.replace('\nswitchMode(true);', '\n'+addition+'\nswitchMode(true);'))
