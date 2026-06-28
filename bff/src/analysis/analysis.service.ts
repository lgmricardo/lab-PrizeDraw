import { Injectable } from '@nestjs/common';
import { BackendClientService } from '../backend-client/backend-client.service';
import {
  AdvancedModelsPayload,
  BackendAdvancedModels,
  BackendBayesian,
  BackendDistribution,
  BackendFrequency,
  BackendModels,
  BackendNumberStat,
  BackendOverview,
  BackendPairs,
  BackendRules,
  BackendStatisticalTests,
  BackendTimeSeries,
  BackendValidation,
  BayesianPayload,
  CooccurrencePayload,
  DistributionPayload,
  FrequencyPayload,
  ModelsPayload,
  OverviewPayload,
  RulesPayload,
  StatisticalTestsPayload,
  TimeSeriesPayload,
  ValidationPayload,
} from './analysis.types';

// ─── Color helpers ────────────────────────────────────────────────────────────

function zscore_color(z: number): string {
  if (z > 2) return '#ef4444';   // red-500
  if (z > 1) return '#f97316';   // orange-500
  if (z < -2) return '#6366f1';  // indigo-500
  if (z < -1) return '#38bdf8';  // sky-400
  return '#6b7280';              // gray-500 (normal)
}

function chi2_verdict(p: number | null): string {
  if (p === null) return 'Sem dados suficientes';
  if (p < 0.01) return 'Rejeita H₀ com p < 0,01 (desvio muito significativo)';
  if (p < 0.05) return 'Rejeita H₀ com p < 0,05 (desvio significativo)';
  if (p < 0.10) return 'Evidência fraca contra H₀ (p < 0,10)';
  return 'Não rejeita H₀ — distribuição compatível com uniformidade';
}

// ─── Service ─────────────────────────────────────────────────────────────────

@Injectable()
export class AnalysisService {
  constructor(private readonly backend: BackendClientService) {}

  async getOverview(lotteryId: number): Promise<OverviewPayload> {
    return this.backend.get<BackendOverview>(`/api/v1/lotteries/${lotteryId}/analysis/overview`);
  }

  async getFrequency(lotteryId: number): Promise<FrequencyPayload> {
    const raw = await this.backend.get<BackendFrequency>(`/api/v1/lotteries/${lotteryId}/analysis/frequency`);

    const nums = raw.numbers;
    const sorted_by_count = [...nums].sort((a, b) => b.count - a.count);

    // Bar chart arrays
    const x = nums.map((n) => n.number);
    const y = nums.map((n) => n.count);
    const colors = nums.map((n) => zscore_color(n.zscore));
    const hovertext = nums.map(
      (n) =>
        `Nº ${n.number}<br>Contagem: ${n.count}<br>Freq: ${(n.frequency * 100).toFixed(1)}%<br>Z: ${n.zscore.toFixed(2)}<br>Atraso: ${n.delay}`,
    );

    // Heatmap: transpose backend matrix [year][num] → [num][year]
    const heatmap_z: number[][] = [];
    const n_nums = nums.length;
    const n_years = raw.heatmap.years.length;
    for (let ni = 0; ni < n_nums; ni++) {
      const row: number[] = [];
      for (let yi = 0; yi < n_years; yi++) {
        row.push(raw.heatmap.matrix[yi]?.[ni] ?? 0);
      }
      heatmap_z.push(row);
    }

    // Trend arrays (same order as numbers 1..N)
    const trend = {
      numbers: x,
      overall: nums.map((n) => +(n.count / (raw.n_draws || 1)).toFixed(4)),
      last50: nums.map((n) => +(n.last_50_count / Math.min(raw.n_draws, 50)).toFixed(4)),
      last100: nums.map((n) => +(n.last_100_count / Math.min(raw.n_draws, 100)).toFixed(4)),
    };

    return {
      barChart: { x, y, colors, expected_y: raw.expected_count, hovertext },
      heatmap: {
        z: heatmap_z,
        x: raw.heatmap.years,
        y: nums.map((n) => n.number),
      },
      ranking: {
        hot: sorted_by_count.slice(0, 10),
        cold: sorted_by_count.slice(-10).reverse(),
      },
      trend,
      summary: {
        n_draws: raw.n_draws,
        expected_frequency: raw.expected_frequency,
        chi2_statistic: raw.chi2?.statistic ?? null,
        chi2_p_value: raw.chi2?.p_value ?? null,
        chi2_verdict: chi2_verdict(raw.chi2?.p_value ?? null),
      },
    };
  }

  async getDistribution(lotteryId: number): Promise<DistributionPayload> {
    // Aggregate two backend calls — this is what makes the BFF valuable:
    // the frontend gets everything for this tab in one round-trip.
    const [raw, rawFreq] = await Promise.all([
      this.backend.get<BackendDistribution>(`/api/v1/lotteries/${lotteryId}/analysis/distribution`),
      this.backend.get<BackendFrequency>(`/api/v1/lotteries/${lotteryId}/analysis/frequency`),
    ]);

    // Boxplot traces: one per year, sorted
    const boxTraces = Object.entries(raw.sums_by_year)
      .sort(([a], [b]) => Number(a) - Number(b))
      .map(([year, values]) => ({ name: year, y: values }));

    // Parity: x-axis = "0 par", "1 par", ..., y = count
    const parityX = Object.keys(raw.parity.distribution).map((k) => `${k} par`);
    const parityY = Object.values(raw.parity.distribution);

    // Scatter: frequency (count) vs delay — reveals whether "late" numbers are also rare
    const scatter = {
      x: rawFreq.numbers.map((n) => n.count),
      y: rawFreq.numbers.map((n) => n.delay),
      text: rawFreq.numbers.map((n) => `Nº ${n.number}<br>Contagem: ${n.count}<br>Atraso: ${n.delay}<br>Z: ${n.zscore.toFixed(2)}`),
      colors: rawFreq.numbers.map((n) => zscore_color(n.zscore)),
    };

    return {
      histogram: { x: raw.sums },
      boxplot: { traces: boxTraces },
      parity: { x: parityX, y: parityY, mean_even: raw.parity.mean_even },
      decades: {
        x: raw.decades.labels,
        y: raw.decades.counts,
        expected_y: raw.decades.expected,
      },
      scatter,
      summary: raw.summary,
    };
  }

  async getCooccurrence(lotteryId: number): Promise<CooccurrencePayload> {
    const raw = await this.backend.get<BackendPairs>(`/api/v1/lotteries/${lotteryId}/analysis/pairs`);

    if (raw.n_draws === 0) {
      return {
        heatmap: { z: [], x: [], y: [] },
        top_pairs: [],
        network: { nodes: [], edges: [] },
        hub_numbers: [],
        summary: { n_draws: 0, expected_pair: 0, total_numbers: 0 },
      };
    }

    const n = raw.matrix.length;
    const numbers = Array.from({ length: n }, (_, i) => i + 1);

    // Heatmap: use the symmetric co-occurrence matrix directly
    // Set diagonal to null so it doesn't dominate the color scale
    const heatmapZ = raw.matrix.map((row, i) =>
      row.map((val, j) => (i === j ? null : val)),
    );

    // Top 20 pairs with a human-readable label
    const top20 = raw.top_pairs.slice(0, 20).map((p) => ({
      ...p,
      label: `${p.a.toString().padStart(2, '0')} + ${p.b.toString().padStart(2, '0')}`,
    }));

    // Network: nodes = numbers with hub rank, edges = top pairs by lift
    const hubRankMap = new Map(raw.hub_numbers.map((h, idx) => [h.number, idx + 1]));
    const nodes = numbers.map((n) => ({
      id: n,
      count: raw.matrix[n - 1].reduce((a, b) => a + b, 0),
      hub_rank: hubRankMap.get(n) ?? null,
    }));

    // Edges: strong pairs (lift > 1.15) for the network, capped at 80
    const edges = raw.top_pairs
      .filter((p) => p.lift > 1.15)
      .slice(0, 80)
      .map((p) => ({ a: p.a, b: p.b, weight: p.count, lift: p.lift }));

    return {
      heatmap: { z: heatmapZ as number[][], x: numbers, y: numbers },
      top_pairs: top20,
      network: { nodes, edges },
      hub_numbers: raw.hub_numbers.slice(0, 15),
      summary: { n_draws: raw.n_draws, expected_pair: raw.expected_pair, total_numbers: n },
    };
  }

  async getBayesian(lotteryId: number, priorStrength: number): Promise<BayesianPayload> {
    const raw = await this.backend.get<BackendBayesian>(
      `/api/v1/lotteries/${lotteryId}/analysis/bayesian?prior_strength=${priorStrength}`,
    );

    if (raw.n_draws === 0) {
      return {
        credible_intervals: { numbers: [], mle_pct: [], naive_mean_pct: [], naive_lower_pct: [], naive_upper_pct: [], hier_mean_pct: [], hier_lower_pct: [], hier_upper_pct: [], p_null_pct: 0, colors: [] },
        bayes_factors: { numbers: [], log_bf: [], colors: [], categories: [], hovertext: [] },
        shrinkage_scatter: { x_mle: [], y_hier: [], colors: [], hovertext: [], p_null_pct: 0 },
        posterior_densities: { traces: [], p_null: 0 },
        top_divergent: [],
        summary: { n_draws: 0, p_null_pct: 0, prior_strength: priorStrength, hyperparams: { alpha: 0, beta: 0, kappa: 0, mu: 0 }, n_h0: 0, n_h1: 0, n_inconclusive: 0, mean_shrinkage_pct: 0, max_shrinkage_pct: 0 },
      };
    }

    const p100 = 100; // factor to convert probability → percentage
    const nums = [...raw.numbers].sort((a, b) => a.number - b.number); // sorted by number for charts
    const p_null_pct = raw.p_null * p100;

    // Category counts
    const n_h1 = raw.numbers.filter((n) => n.log10_bf > 0.5).length;
    const n_h0 = raw.numbers.filter((n) => n.log10_bf < -0.5).length;
    const n_inconclusive = raw.numbers.length - n_h1 - n_h0;

    // ── Credible intervals chart ────────────────────────────────────────────
    const credible_intervals: BayesianPayload['credible_intervals'] = {
      numbers:         nums.map((n) => n.number),
      mle_pct:         nums.map((n) => +(n.mle * p100).toFixed(3)),
      naive_mean_pct:  nums.map((n) => +(n.naive_mean * p100).toFixed(3)),
      naive_lower_pct: nums.map((n) => +(n.naive_lower * p100).toFixed(3)),
      naive_upper_pct: nums.map((n) => +(n.naive_upper * p100).toFixed(3)),
      hier_mean_pct:   nums.map((n) => +(n.hier_mean * p100).toFixed(3)),
      hier_lower_pct:  nums.map((n) => +(n.hier_lower * p100).toFixed(3)),
      hier_upper_pct:  nums.map((n) => +(n.hier_upper * p100).toFixed(3)),
      p_null_pct,
      colors:          nums.map((n) => n.bf_color),
    };

    // ── Bayes factors chart ─────────────────────────────────────────────────
    const bayes_factors: BayesianPayload['bayes_factors'] = {
      numbers:    nums.map((n) => n.number),
      log_bf:     nums.map((n) => n.log10_bf),
      colors:     nums.map((n) => n.bf_color),
      categories: nums.map((n) => n.bf_category),
      hovertext:  nums.map((n) =>
        `Nº ${n.number}<br>log₁₀(BF) = ${n.log10_bf.toFixed(2)}<br>${n.bf_category}<br>Contagem: ${n.count}`,
      ),
    };

    // ── Shrinkage scatter (MLE × hierárquico) ───────────────────────────────
    const shrinkage_scatter: BayesianPayload['shrinkage_scatter'] = {
      x_mle:     nums.map((n) => +(n.mle * p100).toFixed(3)),
      y_hier:    nums.map((n) => +(n.hier_mean * p100).toFixed(3)),
      colors:    nums.map((n) => n.bf_color),
      hovertext: nums.map((n) =>
        `Nº ${n.number}<br>MLE: ${(n.mle * 100).toFixed(2)}%<br>Hierárquico: ${(n.hier_mean * 100).toFixed(2)}%<br>Shrinkage: ${(n.shrinkage * 100).toFixed(1)}%`,
      ),
      p_null_pct,
    };

    // ── Posterior density curves (top-5 divergent) ──────────────────────────
    const palette = ['#ef4444', '#f97316', '#facc15', '#38bdf8', '#6366f1'];
    const topPdfs = raw.posterior_pdfs.slice(0, 5);
    const posterior_densities: BayesianPayload['posterior_densities'] = {
      traces: topPdfs.map((pdf, idx) => ({
        number:  pdf.number,
        x:       pdf.x.map((v) => +(v * p100).toFixed(4)),  // convert to %
        y_naive: pdf.y_naive,
        y_hier:  pdf.y_hier,
        color:   palette[idx % palette.length],
      })),
      p_null: p_null_pct,
    };

    // ── Top divergent table ─────────────────────────────────────────────────
    const top_divergent = raw.numbers.slice(0, 15).map((n) => ({
      number:       n.number,
      count:        n.count,
      mle_pct:      +(n.mle * p100).toFixed(2),
      hier_pct:     +(n.hier_mean * p100).toFixed(2),
      log10_bf:     n.log10_bf,
      bf_category:  n.bf_category,
      ci_lower_pct: +(n.hier_lower * p100).toFixed(2),
      ci_upper_pct: +(n.hier_upper * p100).toFixed(2),
    }));

    return {
      credible_intervals,
      bayes_factors,
      shrinkage_scatter,
      posterior_densities,
      top_divergent,
      summary: {
        n_draws:           raw.n_draws,
        p_null_pct,
        prior_strength:    raw.prior_strength,
        hyperparams:       raw.hyperparams,
        n_h0,
        n_h1,
        n_inconclusive,
        mean_shrinkage_pct: raw.shrinkage_summary.mean_pct,
        max_shrinkage_pct:  raw.shrinkage_summary.max_pct,
      },
    };
  }

  async getModels(lotteryId: number): Promise<ModelsPayload> {
    const raw = await this.backend.get<BackendModels>(
      `/api/v1/lotteries/${lotteryId}/analysis/models`,
    );

    if (raw.n_draws === 0) {
      return {
        n_draws: 0, pca: { scree: { components: [], variance: [], cumulative: [] }, draw_scatter: { x: [], y: [], years: [], contests: [], colors: [] }, number_scatter: { x: [], y: [], numbers: [] } },
        clustering: { n_clusters: 0, silhouette_score: 0, scatter: { x: [], y: [], numbers: [], labels: [], colors: [] }, profiles: {} },
        model_comparison: { names: [], auc: [], brier: [], descriptions: [] },
        feature_importance: { names: [], values: [] },
        auc_per_number: { numbers: [], lr: [], rf: [] },
        meta: { n_train_draws: 0, n_test_draws: 0, n_train_samples: 0, n_test_samples: 0 },
      };
    }

    // ── PCA scree plot ──────────────────────────────────────────────────────
    const n_comp = raw.pca.explained_variance_ratio.length;
    const scree = {
      components:  Array.from({ length: n_comp }, (_, i) => i + 1),
      variance:    raw.pca.explained_variance_ratio.map((v) => +(v * 100).toFixed(2)),
      cumulative:  raw.pca.cumulative_variance.map((v) => +(v * 100).toFixed(2)),
    };

    // ── Draw scatter: colour by year ────────────────────────────────────────
    const years = raw.pca.draw_scatter_2d.years;
    const minYear = Math.min(...years);
    const maxYear = Math.max(...years);
    const DRAW_PALETTE = ['#6366f1','#38bdf8','#34d399','#facc15','#f97316','#ef4444','#a78bfa','#fb7185'];
    const yearColorMap: Record<number, string> = {};
    const uniqueYears = [...new Set(years)].sort();
    uniqueYears.forEach((y, i) => { yearColorMap[y] = DRAW_PALETTE[i % DRAW_PALETTE.length]; });

    const draw_scatter = {
      ...raw.pca.draw_scatter_2d,
      colors: years.map((y) => yearColorMap[y]),
    };

    // ── Cluster scatter: palette per cluster ────────────────────────────────
    const CLUSTER_PALETTE = ['#ef4444','#38bdf8','#34d399','#facc15','#a78bfa'];
    const clusterColors = raw.clustering.labels.map(
      (l) => CLUSTER_PALETTE[l % CLUSTER_PALETTE.length],
    );

    // ── Model comparison ────────────────────────────────────────────────────
    const modelEntries = Object.entries(raw.models.models);
    const model_comparison = {
      names:        modelEntries.map(([n]) => n),
      auc:          modelEntries.map(([, v]) => v.auc),
      brier:        modelEntries.map(([, v]) => v.brier),
      descriptions: modelEntries.map(([, v]) => v.description),
    };

    return {
      n_draws: raw.n_draws,
      pca: { scree, draw_scatter, number_scatter: raw.pca.number_scatter_2d },
      clustering: {
        n_clusters:       raw.clustering.n_clusters,
        silhouette_score: raw.clustering.silhouette_score,
        scatter: {
          x:       raw.clustering.x_2d,
          y:       raw.clustering.y_2d,
          numbers: raw.clustering.numbers,
          labels:  raw.clustering.labels,
          colors:  clusterColors,
        },
        profiles: raw.clustering.cluster_profiles,
      },
      model_comparison,
      feature_importance: raw.models.rf_feature_importance,
      auc_per_number:     raw.models.auc_per_number,
      meta: {
        n_train_draws:   raw.models.n_train_draws,
        n_test_draws:    raw.models.n_test_draws,
        n_train_samples: raw.models.n_train_samples,
        n_test_samples:  raw.models.n_test_samples,
      },
    };
  }

  async getValidation(lotteryId: number): Promise<ValidationPayload> {
    const raw = await this.backend.get<BackendValidation>(
      `/api/v1/lotteries/${lotteryId}/analysis/validation`,
    );

    const ROC_COLORS: Record<string, string> = {
      lr: '#38bdf8',
      rf: '#34d399',
    };

    const roc_traces = Object.entries(raw.roc_curves).map(([key, v]) => ({
      name:  key === 'lr' ? 'Regressão Logística' : 'Random Forest',
      fpr:   v.fpr,
      tpr:   v.tpr,
      auc:   v.auc,
      color: ROC_COLORS[key] ?? '#6b7280',
    }));

    const calibration_traces = Object.entries(raw.calibration).map(([key, v]) => ({
      name:      key === 'lr' ? 'Regressão Logística' : 'Random Forest',
      prob_pred: v.prob_pred,
      prob_true: v.prob_true,
      color:     ROC_COLORS[key] ?? '#6b7280',
    }));

    const model_results = Object.entries(raw.model_results).map(([name, v]) => ({
      name,
      auc:         v.auc,
      brier:       v.brier,
      log_loss:    v.log_loss,
      description: v.description,
    }));

    const maxAuc = Math.max(...model_results.map((m) => m.auc));
    const verdict_class: 'ok' | 'warning' | 'info' =
      maxAuc < 0.51 ? 'ok' : maxAuc < 0.53 ? 'warning' : 'info';

    return {
      n_draws:      raw.n_draws,
      n_train:      raw.n_train,
      n_test:       raw.n_test,
      train_period: raw.train_period,
      test_period:  raw.test_period,
      model_results,
      roc_traces,
      calibration_traces,
      rolling_auc:   raw.rolling_auc,
      auc_histogram: {
        x:  raw.auc_per_number.hist_x,
        lr: raw.auc_per_number.hist_lr,
        rf: raw.auc_per_number.hist_rf,
      },
      verdict:       raw.verdict,
      verdict_class,
    };
  }

  async getStatisticalTests(lotteryId: number): Promise<StatisticalTestsPayload> {
    const raw = await this.backend.get<BackendStatisticalTests>(
      `/api/v1/lotteries/${lotteryId}/analysis/statistical-tests`,
    );

    const chi2p = raw.chi2_uniformity?.p_value ?? null;
    const chi2Class = chi2p === null ? 'ok' : chi2p < 0.05 ? 'danger' : chi2p < 0.1 ? 'warning' : 'ok';

    // Overall verdict: most severe finding wins
    const allClasses = [chi2Class] as ('ok' | 'warning' | 'danger')[];
    const runsp = raw.runs?.sum_runs_test?.p_value ?? null;
    if (runsp !== null) allClasses.push(runsp < 0.05 ? 'danger' : runsp < 0.1 ? 'warning' : 'ok');

    const overallClass: 'ok' | 'warning' | 'danger' = allClasses.includes('danger')
      ? 'danger'
      : allClasses.includes('warning')
      ? 'warning'
      : 'ok';

    const overallVerdict =
      overallClass === 'danger'
        ? 'Desvios estatisticamente significativos detectados'
        : overallClass === 'warning'
        ? 'Evidências fracas de desvio — pode ser ruído amostral'
        : 'Nenhum desvio significativo detectado — compatível com aleatoriedade';

    const zNums = raw.zscores?.numbers ?? [];

    return {
      chi2: {
        statistic: raw.chi2_uniformity?.statistic ?? null,
        p_value: chi2p,
        dof: raw.chi2_uniformity?.dof ?? null,
        verdict: chi2_verdict(chi2p),
        verdict_class: chi2Class,
      },
      entropy: raw.entropy ?? null,
      runs: raw.runs?.sum_runs_test ?? null,
      zscores: {
        top_divergent: zNums.slice(0, 15),
        n_significant: raw.zscores?.n_significant ?? 0,
        expected_significant_by_chance: raw.zscores?.expected_significant_by_chance ?? 0,
        expected_count: raw.zscores?.expected_count ?? 0,
        all_numbers: zNums,
      },
      summary: { n_draws: raw.n_draws, overall_verdict: overallVerdict, overall_class: overallClass },
    };
  }

  async getTimeSeries(lotteryId: number): Promise<TimeSeriesPayload> {
    const raw = await this.backend.get<BackendTimeSeries>(
      `/api/v1/lotteries/${lotteryId}/analysis/timeseries`,
    );

    const allInsignificant = raw.ljung_box.p_values.every((p) => p > 0.05);
    const lb_verdict = allInsignificant
      ? 'Todos os p-valores > 0,05: soma dos sorteios é ruído branco — sem autocorrelação'
      : `${raw.ljung_box.p_values.filter((p) => p <= 0.05).length} lag(s) com p ≤ 0,05 — autocorrelação marginal detectada`;

    const gapVerdict =
      raw.gaps.ks_pval > 0.05
        ? 'Intervalo entre aparições segue Geométrica(p) — independência confirmada'
        : `KS p=${raw.gaps.ks_pval.toFixed(3)}: desvio da Geométrica detectado (típico com n=${raw.n_draws} — pequena mas estatisticamente significativa)`;

    const maxAbsAutocorr = Math.max(...raw.autocorr_per_number.autocorr.map(Math.abs));

    return {
      n_draws: raw.n_draws,
      acf: raw.acf,
      pacf: raw.pacf,
      ljung_box: { ...raw.ljung_box, verdict: lb_verdict, all_insignificant: allInsignificant },
      markov: raw.markov,
      gaps: { ...raw.gaps, verdict: gapVerdict },
      autocorr_per_number: { ...raw.autocorr_per_number, max_abs: maxAbsAutocorr },
      sum_trend: raw.sum_trend,
      arima: (raw as any).arima ?? null,
    };
  }

  async getAdvancedModels(lotteryId: number): Promise<AdvancedModelsPayload> {
    const raw = await this.backend.get<BackendAdvancedModels>(
      `/api/v1/lotteries/${lotteryId}/analysis/advanced-models`,
    );

    const PALETTE: Record<string, string> = {
      'Baseline': '#6b7280',
      'Naive Bayes': '#f97316',
      'SVM (Linear)': '#a78bfa',
      'MLP (Rede Neural)': '#34d399',
      'RNN (janela)': '#38bdf8',
      'XGBoost': '#facc15',
    };

    const roc_traces = Object.entries(raw.roc_curves).map(([name, v]) => ({
      name,
      fpr: v.fpr,
      tpr: v.tpr,
      auc: v.auc,
      color: PALETTE[name] ?? '#6b7280',
    }));

    return {
      n_draws: raw.n_draws,
      n_train_draws: raw.n_train_draws,
      n_test_draws: raw.n_test_draws,
      feature_names: raw.feature_names,
      xgboost_available: raw.xgboost_available,
      model_comparison: raw.model_comparison,
      roc_traces,
      fi_xgboost: raw.fi_xgboost,
    };
  }

  async getRules(lotteryId: number): Promise<RulesPayload> {
    const raw = await this.backend.get<BackendRules>(
      `/api/v1/lotteries/${lotteryId}/analysis/rules`,
    );
    return { n_draws: raw.n_draws, dbscan: raw.dbscan, apriori: raw.apriori };
  }
}
