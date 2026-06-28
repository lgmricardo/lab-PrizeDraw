import axios from 'axios';

const api = axios.create({ baseURL: '/api', timeout: 30_000 });

// ─── Shapes returned by BFF ───────────────────────────────────────────────────

export interface NumberStat {
  number: number;
  count: number;
  frequency: number;
  zscore: number;
  delay: number;
  last_50_count: number;
  last_100_count: number;
}

export interface FrequencyPayload {
  barChart: {
    x: number[];
    y: number[];
    colors: string[];
    expected_y: number;
    hovertext: string[];
  };
  heatmap: {
    z: number[][];
    x: number[];
    y: number[];
  };
  ranking: {
    hot: NumberStat[];
    cold: NumberStat[];
  };
  trend: {
    numbers: number[];
    overall: number[];
    last50: number[];
    last100: number[];
  };
  summary: {
    n_draws: number;
    expected_frequency: number;
    chi2_statistic: number | null;
    chi2_p_value: number | null;
    chi2_verdict: string;
  };
}

export interface DistributionPayload {
  histogram: { x: number[] };
  boxplot: { traces: { name: string; y: number[] }[] };
  parity: { x: string[]; y: number[]; mean_even: number };
  decades: { x: string[]; y: number[]; expected_y: number };
  scatter: {
    x: number[];
    y: number[];
    text: string[];
    colors: string[];
  };
  summary: {
    mean: number;
    std: number;
    min: number;
    max: number;
    median: number;
    theoretical_mean: number;
    normality_p_value: number | null;
  };
}

// ─── Fase 2 shapes ───────────────────────────────────────────────────────────

export interface PairStat {
  a: number;
  b: number;
  count: number;
  expected: number;
  zscore: number;
  lift: number;
  label: string;
}

export interface CooccurrencePayload {
  heatmap: { z: number[][]; x: number[]; y: number[] };
  top_pairs: PairStat[];
  network: {
    nodes: { id: number; count: number; hub_rank: number | null }[];
    edges: { a: number; b: number; weight: number; lift: number }[];
  };
  hub_numbers: { number: number; strong_pair_count: number }[];
  summary: { n_draws: number; expected_pair: number; total_numbers: number };
}

export interface ZscoreItem {
  number: number;
  count: number;
  expected: number;
  zscore: number;
  p_value: number;
  significant: boolean;
}

export interface StatisticalTestsPayload {
  chi2: {
    statistic: number | null;
    p_value: number | null;
    dof: number | null;
    verdict: string;
    verdict_class: 'ok' | 'warning' | 'danger';
  };
  entropy: {
    observed_entropy_bits: number;
    max_entropy_bits: number;
    efficiency: number;
    efficiency_pct: number;
    interpretation: string;
  } | null;
  runs: {
    runs_observed: number;
    runs_expected: number;
    z_statistic: number;
    p_value: number;
    verdict: string;
    description: string;
  } | null;
  zscores: {
    top_divergent: ZscoreItem[];
    n_significant: number;
    expected_significant_by_chance: number;
    expected_count: number;
    all_numbers: ZscoreItem[];
  };
  summary: {
    n_draws: number;
    overall_verdict: string;
    overall_class: 'ok' | 'warning' | 'danger';
  };
}

// ─── Fase 3 ───────────────────────────────────────────────────────────────────

export interface BayesianPayload {
  credible_intervals: {
    numbers: number[];
    mle_pct: number[];
    naive_mean_pct: number[];
    naive_lower_pct: number[];
    naive_upper_pct: number[];
    hier_mean_pct: number[];
    hier_lower_pct: number[];
    hier_upper_pct: number[];
    p_null_pct: number;
    colors: string[];
  };
  bayes_factors: {
    numbers: number[];
    log_bf: number[];
    colors: string[];
    categories: string[];
    hovertext: string[];
  };
  shrinkage_scatter: {
    x_mle: number[];
    y_hier: number[];
    colors: string[];
    hovertext: string[];
    p_null_pct: number;
  };
  posterior_densities: {
    traces: { number: number; x: number[]; y_naive: number[]; y_hier: number[]; color: string }[];
    p_null: number;
  };
  top_divergent: {
    number: number;
    count: number;
    mle_pct: number;
    hier_pct: number;
    log10_bf: number;
    bf_category: string;
    ci_lower_pct: number;
    ci_upper_pct: number;
  }[];
  summary: {
    n_draws: number;
    p_null_pct: number;
    prior_strength: number;
    hyperparams: { alpha: number; beta: number; kappa: number; mu: number };
    n_h0: number;
    n_h1: number;
    n_inconclusive: number;
    mean_shrinkage_pct: number;
    max_shrinkage_pct: number;
  };
}

// ─── Fases 4 & 5 ─────────────────────────────────────────────────────────────

export interface ModelsPayload {
  n_draws: number;
  pca: {
    scree: { components: number[]; variance: number[]; cumulative: number[] };
    draw_scatter: { x: number[]; y: number[]; years: number[]; contests: number[]; colors: string[] };
    number_scatter: { x: number[]; y: number[]; numbers: number[] };
  };
  clustering: {
    n_clusters: number;
    silhouette_score: number;
    scatter: { x: number[]; y: number[]; numbers: number[]; labels: number[]; colors: string[] };
    profiles: Record<string, { numbers: number[]; mean_freq: number; count: number }>;
  };
  model_comparison: { names: string[]; auc: number[]; brier: number[]; descriptions: string[] };
  feature_importance: { names: string[]; values: number[] };
  auc_per_number: { numbers: number[]; lr: number[]; rf: number[] };
  meta: { n_train_draws: number; n_test_draws: number; n_train_samples: number; n_test_samples: number };
}

export interface AdvancedModelsPayload {
  n_draws: number; n_train_draws: number; n_test_draws: number;
  feature_names: string[]; xgboost_available: boolean;
  model_comparison: { names: string[]; auc: number[]; brier: number[]; descriptions: string[] };
  roc_traces: { name: string; fpr: number[]; tpr: number[]; auc: number; color: string }[];
  fi_xgboost: { names: string[]; values: number[] } | null;
}

export interface RulesPayload {
  n_draws: number;
  dbscan: {
    numbers: number[]; x: number[]; y: number[]; labels: number[];
    n_clusters: number; n_noise: number; noise_fraction: number; silhouette: number; eps_used: number;
    cluster_profiles: Record<string, { numbers: number[]; count: number; mean_freq: number }>;
  };
  apriori: {
    available: boolean; n_rules?: number; n_top_rules?: number;
    rules?: { antecedents: number[]; consequents: number[]; support: number; confidence: number; lift: number }[];
    pair_support_hist?: { values: number[]; expected: number; mean: number };
    expected_pair_support?: number; min_support_used?: number; error?: string;
  };
}

export interface TimeSeriesPayload {
  n_draws: number;
  acf: { lags: number[]; values: number[]; confidence: number };
  pacf: { lags: number[]; values: number[]; confidence: number };
  ljung_box: { lags: number[]; statistics: number[]; p_values: number[]; verdict: string; all_insignificant: boolean };
  markov: { numbers: number[]; p_given_appeared: number[]; p_given_not_appeared: number[]; base_rate: number };
  gaps: { bin_centers: number[]; observed: number[]; expected: number[]; ks_stat: number; ks_pval: number; mean_gap: number; expected_mean_gap: number; verdict: string };
  autocorr_per_number: { numbers: number[]; autocorr: number[]; max_abs: number };
  sum_trend: { contests: number[]; sums: number[]; rolling_mean: number[]; theoretical_mean: number; overall_mean: number };
  arima: {
    best_order: number[]; best_aic: number;
    models_compared: { order: number[]; aic: number; bic: number }[];
    forecast_mean: number[]; forecast_lower: number[]; forecast_upper: number[];
    resid_acf: number[]; resid_conf: number;
  } | null;
}

export interface ValidationPayload {
  n_draws: number;
  n_train: number;
  n_test: number;
  train_period: { first: string; last: string };
  test_period: { first: string; last: string };
  model_results: { name: string; auc: number; brier: number; log_loss: number; description: string }[];
  roc_traces: { name: string; fpr: number[]; tpr: number[]; auc: number; color: string }[];
  calibration_traces: { name: string; prob_pred: number[]; prob_true: number[]; color: string }[];
  rolling_auc: { contests: number[]; lr: number[]; rf: number[] };
  auc_histogram: { x: number[]; lr: number[]; rf: number[] };
  verdict: string;
  verdict_class: 'ok' | 'warning' | 'info';
}

export interface OverviewPayload {
  n_draws: number;
  date_range: {
    first: string;
    last: string;
    first_contest: number;
    last_contest: number;
  } | null;
  recent_draws: { contest_number: number; draw_date: string; numbers: number[] }[];
  summary: {
    mean_sum: number;
    std_sum: number;
    min_sum: number;
    max_sum: number;
    theoretical_mean: number;
  };
}

// ─── API calls ────────────────────────────────────────────────────────────────

export const analysisApi = {
  overview: (lotteryId: number) =>
    api.get<OverviewPayload>(`/lotteries/${lotteryId}/analysis/overview`).then((r) => r.data),

  frequency: (lotteryId: number) =>
    api.get<FrequencyPayload>(`/lotteries/${lotteryId}/analysis/frequency`).then((r) => r.data),

  distribution: (lotteryId: number) =>
    api.get<DistributionPayload>(`/lotteries/${lotteryId}/analysis/distribution`).then((r) => r.data),

  cooccurrence: (lotteryId: number) =>
    api.get<CooccurrencePayload>(`/lotteries/${lotteryId}/analysis/cooccurrence`).then((r) => r.data),

  statisticalTests: (lotteryId: number) =>
    api.get<StatisticalTestsPayload>(`/lotteries/${lotteryId}/analysis/statistical-tests`).then((r) => r.data),

  bayesian: (lotteryId: number, priorStrength = 1.0) =>
    api.get<BayesianPayload>(`/lotteries/${lotteryId}/analysis/bayesian?prior_strength=${priorStrength}`).then((r) => r.data),

  models: (lotteryId: number) =>
    api.get<ModelsPayload>(`/lotteries/${lotteryId}/analysis/models`).then((r) => r.data),

  validation: (lotteryId: number) =>
    api.get<ValidationPayload>(`/lotteries/${lotteryId}/analysis/validation`).then((r) => r.data),

  timeseries: (lotteryId: number) =>
    api.get<TimeSeriesPayload>(`/lotteries/${lotteryId}/analysis/timeseries`).then((r) => r.data),

  advancedModels: (lotteryId: number) =>
    api.get<AdvancedModelsPayload>(`/lotteries/${lotteryId}/analysis/advanced-models`).then((r) => r.data),

  rules: (lotteryId: number) =>
    api.get<RulesPayload>(`/lotteries/${lotteryId}/analysis/rules`).then((r) => r.data),
};

// ─── Shared composable for loading state ─────────────────────────────────────

import { ref } from 'vue';

export function useAnalysis<T>(fetcher: () => Promise<T>) {
  const data = ref<T | null>(null);
  const loading = ref(false);
  const error = ref<string | null>(null);

  async function load() {
    loading.value = true;
    error.value = null;
    try {
      data.value = await fetcher();
    } catch (e: any) {
      error.value = e?.response?.data?.detail ?? e?.message ?? 'Erro ao carregar análise';
    } finally {
      loading.value = false;
    }
  }

  return { data, loading, error, load };
}
