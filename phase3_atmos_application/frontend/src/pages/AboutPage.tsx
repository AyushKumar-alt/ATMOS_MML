import React from 'react';

const ArchitectureDiagram: React.FC = () => (
  <div className="overflow-x-auto border border-[#27272a] bg-[#09090b] p-4">
    <svg viewBox="0 0 980 310" role="img" aria-labelledby="architecture-title architecture-desc" className="min-w-[760px] w-full">
      <title id="architecture-title">E1 and E2 cloud-removal model inputs and outputs</title>
      <desc id="architecture-desc">E1 maps 13 Sentinel-2 channels through an optical projection and U-Net to 13 reconstructed optical bands. E2 projects 13 optical and two SAR channels separately, fuses the features, and uses the U-Net to produce 13 optical bands.</desc>
      <defs>
        <marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
          <path d="M0,0 L8,4 L0,8 Z" fill="#71717a" />
        </marker>
      </defs>
      <text x="12" y="24" fill="#a1a1aa" fontSize="12" fontFamily="monospace">E1 · OPTICAL-ONLY</text>
      <g fill="#111114" stroke="#3f3f46">
        <rect x="12" y="42" width="160" height="56" />
        <rect x="248" y="42" width="172" height="56" />
        <rect x="496" y="42" width="172" height="56" />
        <rect x="744" y="42" width="205" height="56" />
      </g>
      <g fill="#fafafa" fontSize="12" textAnchor="middle">
        <text x="92" y="66">Sentinel-2</text><text x="92" y="83">13 channels</text>
        <text x="334" y="66">Optical projection</text><text x="334" y="83">32 features</text>
        <text x="582" y="66">U-Net</text><text x="582" y="83">encoder / decoder</text>
        <text x="846" y="66">Reconstructed optical</text><text x="846" y="83">13 channels</text>
      </g>
      <g stroke="#71717a" strokeWidth="1.5" markerEnd="url(#arrow)">
        <line x1="172" y1="70" x2="242" y2="70" /><line x1="420" y1="70" x2="490" y2="70" /><line x1="668" y1="70" x2="738" y2="70" />
      </g>

      <line x1="12" y1="140" x2="949" y2="140" stroke="#27272a" />
      <text x="12" y="166" fill="#a1a1aa" fontSize="12" fontFamily="monospace">E2 · SAR-OPTICAL EARLY FUSION</text>
      <g fill="#111114" stroke="#3f3f46">
        <rect x="12" y="186" width="150" height="48" />
        <rect x="12" y="250" width="150" height="48" />
        <rect x="226" y="186" width="150" height="48" />
        <rect x="226" y="250" width="150" height="48" />
        <rect x="438" y="218" width="150" height="56" />
        <rect x="650" y="218" width="150" height="56" />
        <rect x="850" y="218" width="99" height="56" />
      </g>
      <g fill="#fafafa" fontSize="11" textAnchor="middle">
        <text x="87" y="207">Sentinel-2</text><text x="87" y="222">13 channels</text>
        <text x="87" y="271">Sentinel-1</text><text x="87" y="286">VV + VH</text>
        <text x="301" y="207">Optical projection</text><text x="301" y="222">16 features</text>
        <text x="301" y="271">SAR projection</text><text x="301" y="286">16 features</text>
        <text x="513" y="241">Feature fusion</text><text x="513" y="258">32 features</text>
        <text x="725" y="241">U-Net</text><text x="725" y="258">encoder / decoder</text>
        <text x="899" y="241">13 optical</text><text x="899" y="258">channels</text>
      </g>
      <g stroke="#71717a" strokeWidth="1.5" fill="none" markerEnd="url(#arrow)">
        <line x1="162" y1="210" x2="220" y2="210" /><line x1="162" y1="274" x2="220" y2="274" />
        <line x1="376" y1="210" x2="430" y2="238" /><line x1="376" y1="274" x2="430" y2="254" />
        <line x1="588" y1="246" x2="644" y2="246" /><line x1="800" y1="246" x2="844" y2="246" />
      </g>
    </svg>
  </div>
);

const SpecTable: React.FC<{ rows: [string, string][] }> = ({ rows }) => (
  <dl className="divide-y divide-[#27272a]">
    {rows.map(([label, value]) => (
      <div key={label} className="grid grid-cols-1 gap-1 py-2.5 sm:grid-cols-[220px_1fr] sm:gap-4">
        <dt className="text-[11px] text-[#71717a]">{label}</dt>
        <dd className="text-xs leading-relaxed text-[#d4d4d8]">{value}</dd>
      </div>
    ))}
  </dl>
);

export const AboutPage: React.FC = () => (
  <div className="page-stack max-w-5xl">
    <div>
      <div className="text-[10px] uppercase tracking-[0.14em] text-[#71717a]">Technical specification</div>
      <h2 className="mt-1 text-lg font-medium text-[#fafafa]">About the Research</h2>
      <p className="mt-1 max-w-3xl text-xs leading-relaxed text-[#a1a1aa]">
        ATMOS presents a controlled comparison of optical-only reconstruction and early fusion of Sentinel-1 SAR with Sentinel-2 optical imagery.
      </p>
    </div>

    <section className="section-surface px-4 py-4">
      <h3 className="mb-3 text-sm font-medium text-[#fafafa]">Research objective</h3>
      <p className="max-w-4xl text-xs leading-relaxed text-[#a1a1aa]">
        Evaluate whether adding two Sentinel-1 polarization channels to cloudy Sentinel-2 input changes multispectral reconstruction performance on valid pixels in the paired clear temporal reference target. Metrics are computed against an acquisition on a different date; this target is not same-time ground truth.
      </p>
    </section>

    <section className="section-surface px-4 py-4">
      <h3 className="mb-3 text-sm font-medium text-[#fafafa]">Dataset and preprocessing</h3>
      <SpecTable rows={[
        ['Benchmark source', 'AllClear Sentinel-1/Sentinel-2 triplets selected through the Phase 14G manifest pipeline.'],
        ['Manifest cohorts', 'Training: 50 ROIs · Primary validation: 10 · Secondary validation: 7 · Fresh held-out test: 15.'],
        ['Sentinel-2 channels', '13 bands; raw reflectance clipped to [0, 10000] then divided by 10000 to produce [0, 1].'],
        ['Sentinel-1 VV', 'Backscatter in dB clipped to [-25, 0], shifted by +25 and divided by 25.'],
        ['Sentinel-1 VH', 'Backscatter in dB clipped to [-32.5, 0], shifted by +32.5 and divided by 32.5.'],
        ['Target-valid mask', 'Target pixels where clouds_30 == 0 and shadows_thres_30 == 0; metrics use this mask.'],
        ['RGB visualization', 'B04/B03/B02 order (red/green/blue); display values clipped after division by 0.35. This is display scaling, not model preprocessing.'],
      ]} />
    </section>

    <section className="section-surface px-4 py-4">
      <h3 className="mb-3 text-sm font-medium text-[#fafafa]">Model architecture</h3>
      <ArchitectureDiagram />
      <div className="mt-3 overflow-x-auto">
        <table className="data-table min-w-[700px] text-xs">
          <thead><tr><th>Experiment</th><th>Inputs</th><th>Outputs</th><th className="text-right">Parameters</th><th className="text-right">Best epoch</th></tr></thead>
          <tbody>
            <tr><td className="text-[#fafafa]">E1 Optical-Only U-Net</td><td>13 S2 bands</td><td>13 optical bands</td><td className="mono-value text-right">1,960,845</td><td className="mono-value text-right">52</td></tr>
            <tr><td className="text-[#fafafa]">E2 SAR-Optical Early Fusion U-Net</td><td>13 S2 + 2 S1 (VV/VH)</td><td>13 optical bands</td><td className="mono-value text-right">1,968,541</td><td className="mono-value text-right">73</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section className="section-surface px-4 py-4">
      <h3 className="mb-3 text-sm font-medium text-[#fafafa]">Training configuration</h3>
      <SpecTable rows={[
        ['Optimizer', 'Adam'],
        ['Learning rate / weight decay', '1e-4 / 1e-4'],
        ['Maximum epochs', '200'],
        ['Early stopping', 'Patience 25 · minimum delta 0.0001'],
        ['Random seed', '42'],
        ['Checkpoint selection', 'Primary validation loss controls checkpoint selection and early stopping. Secondary validation is logged but does not control either.'],
      ]} />
    </section>

    <section className="section-surface px-4 py-4">
      <h3 className="mb-3 text-sm font-medium text-[#fafafa]">Evaluation protocol and statistical testing</h3>
      <SpecTable rows={[
        ['Test design', 'Paired E1/E2 evaluation over the 15 fresh held-out test ROIs; ROI is the paired unit.'],
        ['Primary metrics', 'Masked L1, masked MSE, masked PSNR and masked SSIM on valid target pixels.'],
        ['Statistical tests', 'Two-sided paired Student’s t-test and Wilcoxon signed-rank test. Bonferroni threshold α = 0.0125 across four primary metrics.'],
        ['Interpretation', 'Only masked SSIM reaches the corrected threshold in both tests. No universal SAR superiority claim follows from this pilot.'],
        ['Temporal alignment', 'Input, SAR and clear target acquisitions have temporal offsets reported per ROI.'],
      ]} />
    </section>

    <section className="section-surface px-4 py-4">
      <h3 className="mb-3 text-sm font-medium text-[#fafafa]">Limitations</h3>
      <ul className="list-disc space-y-2 pl-5 text-xs leading-relaxed text-[#a1a1aa]">
        <li>This is a pilot-scale experiment, not an exact reproduction of the official AllClear sequence-to-point benchmark.</li>
        <li>Temporal mismatch exists between cloudy inputs and clear optical reference acquisitions.</li>
        <li>Zero geometric overlap does not prove complete geographic independence.</li>
        <li>The results do not justify a universal claim that SAR improves optical reconstruction in all settings.</li>
        <li>SSIM measures structural similarity and does not establish physical correctness.</li>
        <li>SAR responds to structure and dielectric properties; it provides complementary information, not direct optical-colour recovery.</li>
      </ul>
    </section>
  </div>
);
