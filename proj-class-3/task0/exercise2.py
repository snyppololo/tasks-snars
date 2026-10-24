"""P3.0 exercise 2: test the 80/20 rule for zeta and geometric samples."""
import argparse
from pathlib import Path
import numpy as np
from scipy.special import zeta
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent


def concentration(values):
    """Descending cumulative share, including the origin. Float avoids integer sum overflow."""
    ordered = np.sort(np.asarray(values, dtype=np.float64))[::-1]
    cumulative = np.concatenate(([0.0], np.cumsum(ordered)))
    return np.arange(len(ordered)+1)/len(ordered), cumulative/cumulative[-1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--samples', type=int, default=100000)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--s', type=float, default=2.1)
    parser.add_argument('--output-dir', type=Path, default=ROOT/'output')
    args = parser.parse_args()
    if args.samples < 10 or not np.isfinite(args.s) or args.s <= 2:
        parser.error('Use at least 10 samples and s > 2 to match finite theoretical means.')
    mean = float(zeta(args.s-1, 1)/zeta(args.s, 1))
    p = 1/mean
    # Independent reproducible streams, both distributions supported on 1, 2, ...
    streams = np.random.SeedSequence(args.seed).spawn(2)
    samples = [np.random.default_rng(streams[0]).zipf(args.s, args.samples),
               np.random.default_rng(streams[1]).geometric(p, args.samples)]
    titles = [f'Zeta distribution, s = {args.s:g}', f'Geometric distribution, p = {p:.4f}']
    colors = ['#267a99', '#bd633c']
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':11})
    fig, axes = plt.subplots(1, 2, figsize=(13, 7), sharex=True, sharey=True)
    fig.subplots_adjust(left=.08,right=.97,top=.79,bottom=.28,wspace=.16)
    fig.suptitle('Testing the Pareto 80/20 rule',fontsize=21,fontweight='bold',y=.97)
    fig.text(.5,.91,f'{args.samples:,} values per sample | seed {args.seed} | matched theoretical mean = {mean:.3f}',ha='center')
    lines = ['P3.0 - Exercise 2',f'Samples: {args.samples}; seed: {args.seed}',
             f'Zeta exponent s={args.s}; geometric probability p={p:.8f}',
             f'Both distributions have theoretical mean {mean:.8f} and support 1, 2, ...',
             'Values are sorted from largest to smallest. Percentages describe shares of the sum, not shares of observations.', '']
    results=[]
    for ax, values, title, color in zip(axes,samples,titles,colors):
        x,y=concentration(values)
        count=int(np.ceil(.2*len(values)))
        share=float(y[count])
        needed=int(np.searchsorted(y,.8))
        fraction=needed/len(values)
        results.append(share)
        ax.plot(x*100,y*100,color=color,lw=2.5,label='Observed cumulative share')
        ax.plot([0,100],[0,100],color='#a2abb5',ls=':',label='Equal values reference')
        ax.axvline(20,color='#78828c',ls='--',lw=1)
        ax.axhline(80,color='#78828c',ls='--',lw=1)
        ax.scatter([20],[80],marker='x',s=75,color='#222c38',zorder=5,label='80/20 reference')
        ax.scatter([100*x[count]],[share*100],s=65,color=color,zorder=6)
        ax.set(title=title,xlabel='Largest values included (% of sample)',xlim=(0,100),ylim=(0,102))
        ax.set_xticks(np.arange(0,101,20)); ax.set_yticks(np.arange(0,101,20))
        ax.grid(alpha=.15)
        ax.spines[['top','right']].set_visible(False)
        ax.text(.04,.96,f'Top 20% contributes {share:.1%}',transform=ax.transAxes,va='top',fontweight='bold',
                bbox=dict(facecolor='white',edgecolor='none',alpha=.9))
        ax.text(0,-.20,f'To reach 80% of the total: top {fraction:.1%}\nSample mean: {values.mean():.3f} | largest value: {values.max():,}',
                transform=ax.transAxes,fontsize=10,va='top')
        lines += [title,f'Sample mean: {values.mean():.8f}; maximum: {values.max()}',
                  *[f'Top {q}% share: {y[int(np.ceil(q/100*len(values)))]:.6%}' for q in (10,20,30)],
                  f'Minimum fraction of sample accounting for at least 80%: {fraction:.6%}', '']
    axes[0].set_ylabel('Share of the total sum (%)')
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='upper center',bbox_to_anchor=(.5,.865),ncol=3,frameon=False,fontsize=9)
    relation = 'more' if results[0]>results[1] else 'less'
    comparison=(f'In this sample, the zeta distribution concentrates {relation} of the total in the largest 20% than the geometric distribution.\n'
                'The 80/20 rule is a reference to test, not a guaranteed outcome. Results depend on parameters and random samples.')
    fig.text(.08,.065,comparison,fontsize=10,linespacing=1.6)
    lines += ['Comparison',comparison,
              'The zeta distribution has finite mean for s > 2; variance is infinite for 2 < s <= 3.',
              'With the default s=2.1, extreme observations can make the sample mean and concentration fluctuate substantially.',
              'Matching theoretical means makes the comparison more controlled but does not guarantee equal sample means.',
              'The geometric distribution has an exponentially decreasing tail; zeta probabilities decrease as a power of k.',
              'For sample sizes not divisible by five, the top 20% uses ceil(0.2 * n) observations.']
    args.output_dir.mkdir(parents=True,exist_ok=True)
    fig.savefig(args.output_dir/'exercise2_pareto.png',dpi=180)
    plt.close(fig)
    (args.output_dir/'exercise2_comparison.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('\n'.join(lines))
    print(f'Outputs: {args.output_dir.resolve()}')


if __name__ == '__main__':
    main()
