"""P3.0, exercise 1: normal and continuous power law with sigma intervals.
Run from any directory. Results are saved next to this script in output/.
"""
import argparse
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent
COLORS = ['#b8decf', '#dce9f2', '#edf1f5']


def summarize(samples, mean, sigma):
    return [float(np.mean(np.abs(samples - mean) <= k * sigma)) for k in (1, 2, 3)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--samples', type=int, default=100000)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--alpha', type=float, default=3.5)
    parser.add_argument('--xmin', type=float, default=1.0)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'output')
    args = parser.parse_args()
    if args.samples < 2 or not np.isfinite(args.alpha) or args.alpha <= 3:
        parser.error('Use at least 2 samples and alpha > 3 for finite variance.')
    if not np.isfinite(args.xmin) or args.xmin <= 0:
        parser.error('xmin must be positive and finite.')

    rng = np.random.default_rng(args.seed)
    normal = rng.normal(0, 1, args.samples)
    # NumPy returns a Lomax variable Y. X = xmin * (1 + Y) has the PDF in the slides.
    power = args.xmin * (1 + rng.pareto(args.alpha - 1, args.samples))
    a = args.alpha
    mu = args.xmin * (a - 1) / (a - 2)
    sigma = args.xmin * np.sqrt((a - 1) / ((a - 2)**2 * (a - 3)))
    specs = [('Standard normal', normal, 0.0, 1.0),
             ('Continuous power law', power, mu, sigma)]
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10})
    fig, axes = plt.subplots(1, 2, figsize=(14, 7))
    fig.subplots_adjust(left=.07, right=.97, bottom=.31, top=.80, wspace=.25)
    fig.suptitle('Normal vs continuous power law', fontsize=20, fontweight='bold', y=.97)
    fig.text(.5, .91, f'{args.samples:,} samples per distribution | seed {args.seed} | theoretical means and standard deviations', ha='center')
    lines = ['P3.0 - Exercise 1', f'Samples: {args.samples}; seed: {args.seed}',
             f'Power law: alpha={a}, xmin={args.xmin}; support x >= xmin.',
             'Sigma intervals use theoretical parameters, not sample estimates.', '']
    for ax, (title, samples, mean, sd) in zip(axes, specs):
        # Nested shading: the darker region corresponds to one sigma.
        for k in (3, 2, 1):
            ax.axvspan(mean-k*sd, mean+k*sd, color=COLORS[k-1], zorder=0)
            for bound in (mean-k*sd, mean+k*sd):
                ax.axvline(bound, color='#748394', lw=.7, ls=':', zorder=1)
        if title == 'Standard normal':
            lo, hi = min(-4, samples.min()), max(4, samples.max())
            x = np.linspace(lo, hi, 600)
            pdf = np.exp(-x*x/2) / np.sqrt(2*np.pi)
        else:
            lo, hi = 0, max(args.xmin*6, mean+3*sd)
            x = np.linspace(args.xmin, hi, 600)
            pdf = (a-1)/args.xmin * (x/args.xmin)**(-a)
        # Explicit weights keep full-sample normalization even when the main view is cropped.
        bins = np.linspace(args.xmin if title == 'Continuous power law' else lo, hi, 85)
        ax.hist(samples, bins=bins, weights=np.full(len(samples), 1/(len(samples)*(bins[1]-bins[0]))),
                color='#347f9b', alpha=.7, edgecolor='white', linewidth=.3)
        ax.plot(x, pdf, color='#152f46', lw=1.8, label='Theoretical density')
        ax.axvline(mean, color='#b44c36', lw=1.5, ls='--', label='Theoretical mean')
        ax.set(xlim=(lo, hi), xlabel='Value', ylabel='Probability density', title=title)
        ax.spines[['top', 'right']].set_visible(False)
        ax.legend(loc='upper right', fontsize=8)
        fractions = summarize(samples, mean, sd)
        caption = f'mean = {mean:.3f}, sigma = {sd:.3f}\nWithin 1 sigma: {fractions[0]:.2%}   |   2 sigma: {fractions[1]:.2%}   |   3 sigma: {fractions[2]:.2%}'
        ax.text(0, -.18, caption, transform=ax.transAxes, fontsize=9, va='top')
        lines += [title, f'Theoretical mean={mean:.6f}, sigma={sd:.6f}',
                  f'Sample mean={samples.mean():.6f}, sample sigma={samples.std(ddof=1):.6f}',
                  *[f'Within {k} sigma: {v:.4%}' for k,v in enumerate(fractions,1)], '']
        if title == 'Continuous power law':
            beyond = int(np.sum(samples > hi))
            ax.text(.98, .66, f'Main view ends at {hi:.2f}\n{beyond:,} samples lie above it\nInset shows the full sample range',
                    ha='right', va='top', transform=ax.transAxes, fontsize=8)
            inset = ax.inset_axes([.46,.16,.50,.24])
            logbins=np.geomspace(args.xmin, max(samples.max(),args.xmin*1.01), 40)
            inset.hist(samples,bins=logbins,density=True,color='#347f9b',alpha=.7)
            xx=np.geomspace(args.xmin,logbins[-1],200)
            inset.plot(xx,(a-1)/args.xmin*(xx/args.xmin)**(-a),color='#152f46',lw=1)
            inset.set_xscale('log'); inset.set_yscale('log')
            inset.set_title('Full range, logarithmic axes',fontsize=8)
            inset.tick_params(labelsize=7)
            lines += [f'Main plot upper limit={hi:.6f}; samples above limit={beyond}; full range shown in inset.', '']
    fig.legend(handles=[Patch(facecolor=COLORS[k-1], label=f'Within {k} sigma') for k in (1,2,3)],
               loc='upper center', bbox_to_anchor=(.5,.87), ncol=3, frameon=False)
    comparison = ('The normal distribution is symmetric and concentrated around its mean.\n'
                  'The power law is right-skewed, with many values near the minimum and a long tail of large values.\n'
                  'The normal 68.3%, 95.4%, 99.7% rule does not apply universally to other distributions.')
    fig.text(.07,.08,comparison,fontsize=10,linespacing=1.5)
    lines += ['Comparison',comparison,
              'For this power law, the mean is finite only for alpha > 2 and the variance only for alpha > 3.',
              'Intervals extending below xmin include no probability there. All reported proportions use the complete samples.']
    args.output_dir.mkdir(parents=True,exist_ok=True)
    fig.savefig(args.output_dir/'exercise1_distributions.png',dpi=180)
    plt.close(fig)
    (args.output_dir/'exercise1_comparison.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('\n'.join(lines))
    print(f'Outputs: {args.output_dir.resolve()}')


if __name__ == '__main__':
    main()
