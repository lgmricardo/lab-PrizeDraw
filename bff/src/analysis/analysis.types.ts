// ─── Backend raw shapes ───────────────────────────────────────────────────────

export interface BackendNumberStat {
  number: number;
  count: number;
  frequency: number;
  zscore: number;
  delay: number;
  last_50_count: number;
  last_100_count: number;
}

export interface BackendFrequency {
  n_draws: number;
  expected_count: number;
  expected_frequency: number;
  numbers: BackendNumberStat[];
  chi2: { statistic: number; p_value: number; dof: number } | null;
  heatmap: { years: number[]; matrix: number[][] };
}

export interface BackendDistribution {
  n_draws: number;
  sums: number[];
  sums_by_year: Record<string, number[]>;
  parity: {
    even_counts_per_draw: number[];
    mean_even: number;
    distribution: Record<string, number>;
  };
  decades: { labels: string[]; counts: number[]; expected: number };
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

export interface BackendOverview {
  n_draws: number;
  date_range: { first: string; last: string; first_contest: number; last_contest: number } | null;
  recent_draws: { contest_number: number; draw_date: string; numbers: number[] }[];
  summary: { mean_sum: number; std_sum: number; min_sum: number; max_sum: number; theoretical_mean: number };
}

// ─── BFF formatted shapes (Plotly-ready) ──────────────────────────────────────

export interface PlotlyTrace {
  type: string;
  [key: string]: unknown;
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
    hot: BackendNumberStat[];
    cold: BackendNumberStat[];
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
    x: number[];        // frequency (count)
    y: number[];        // delay (draws since last appearance)
    text: string[];     // "Nº XX"
    colors: string[];   // hot/cold by z-score
  };
  summary: BackendDistribution['summary'];
}

export interface OverviewPayload {
  n_draws: number;
  date_range: BackendOverview['date_range'];
  recent_draws: BackendOverview['recent_draws'];
  summary: BackendOverview['summary'];
}

// ─── Backend raw shapes — Fase 2 ─────────────────────────────────────────────

export interface BackendPair {
  a: number;
  b: number;
  count: number;
  expected: number;
  zscore: number;
  lift: number;
}

export interface BackendPairs {
  n_draws: number;
  expected_pair: number;
  matrix: number[][];
  top_pairs: BackendPair[];
  bottom_pairs: BackendPair[];
  hub_numbers: { number: number; strong_pair_count: number }[];
}

export interface BackendStatisticalTests {
  n_draws: number;
  chi2_uniformity: { statistic: number; p_value: number; dof: number } | null;
  entropy: {
    observed_entropy_bits: number;
    max_entropy_bits: number;
    efficiency: number;
    efficiency_pct: number;
    interpretation: string;
  };
  runs: {
    n_draws: number;
    sum_runs_test: {
      runs_observed: number;
      runs_expected: number;
      z_statistic: number;
      p_value: number;
      verdict: string;
      description: string;
    };
  };
  zscores: {
    n_draws: number;
    expected_count: number;
    numbers: {
      number: number;
      count: number;
      expected: number;
      zscore: number;
      p_value: number;
      significant: boolean;
    }[];
    n_significant: number;
    expected_significant_by_chance: number;
  };
}

// ─── BFF formatted shapes — Fase 2 ───────────────────────────────────────────

export interface CooccurrencePayload {
  heatmap: {
    z: number[][];
    x: number[];
    y: number[];
  };
  top_pairs: (BackendPair & { label: string })[];
  network: {
    nodes: { id: number; count: number; hub_rank: number | null }[];
    edges: { a: number; b: number; weight: number; lift: number }[];
  };
  hub_numbers: BackendPairs['hub_numbers'];
  summary: {
    n_draws: number;
    expected_pair: number;
    total_numbers: number;
  };
}

// ─── Backend raw shapes — Fase 3 ─────────────────────────────────────────────

export interface BackendBayesianNumber {
  number: number;
  count: number;
  mle: number;
  naive_mean: number;
  naive_lower: number;
  naive_upper: number;
  hier_mean: number;
  hier_lower: number;
  hier_upper: number;
  shrinkage: number;
  log10_bf: number;
  bf_category: string;
  bf_color: string;
}

export interface BackendBayesian {
  n_draws: number;
  p_null: number;
  prior_strength: number;
  numbers: BackendBayesianNumber[];
  hyperparams: { alpha: number; beta: number; kappa: number; mu: number };
  shrinkage_summary: { mean_pct: number; max_pct: number };
  posterior_pdfs: { number: number; x: number[]; y_naive: number[]; y_hier: number[] }[];
}

// ─── BFF formatted shapes — Fase 3 ───────────────────────────────────────────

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
    hyperparams: BackendBayesian['hyperparams'];
    n_h0: number;
    n_h1: number;
    n_inconclusive: number;
    mean_shrinkage_pct: number;
    max_shrinkage_pct: number;
  };
}

// ─── Backend raw shapes — Fases 4 & 5 ───────────────────────────────────────

export interface BackendModelResult {
  auc: number;
  brier: number;
  description: string;
}

export interface BackendModels {
  n_draws: number;
  pca: {
    explained_variance_ratio: number[];
    cumulative_variance: number[];
    draw_scatter_2d: { x: number[]; y: number[]; years: number[]; contests: number[] };
    number_scatter_2d: { x: number[]; y: number[]; numbers: number[] };
  };
  clustering: {
    n_clusters: number;
    labels: number[];
    silhouette_score: number;
    numbers: number[];
    x_2d: number[];
    y_2d: number[];
    cluster_profiles: Record<string, { numbers: number[]; mean_freq: number; count: number }>;
  };
  models: {
    n_train_samples: number;
    n_test_samples: number;
    n_train_draws: number;
    n_test_draws: number;
    feature_names: string[];
    models: Record<string, BackendModelResult>;
    rf_feature_importance: { names: string[]; values: number[] };
    auc_per_number: { numbers: number[]; lr: number[]; rf: number[] };
  };
}

export interface BackendValidation {
  n_draws: number;
  n_train: number;
  n_test: number;
  train_period: { first: string; last: string };
  test_period: { first: string; last: string };
  model_results: Record<string, { auc: number; brier: number; log_loss: number; description: string }>;
  roc_curves: Record<string, { fpr: number[]; tpr: number[]; auc: number }>;
  calibration: Record<string, { prob_pred: number[]; prob_true: number[] }>;
  rolling_auc: { contests: number[]; lr: number[]; rf: number[] };
  auc_per_number: { numbers: number[]; lr: number[]; rf: number[]; hist_x: number[]; hist_lr: number[]; hist_rf: number[] };
  verdict: string;
}

// ─── BFF formatted shapes — Fases 4 & 5 ─────────────────────────────────────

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
  model_comparison: {
    names: string[];
    auc: number[];
    brier: number[];
    descriptions: string[];
  };
  feature_importance: { names: string[]; values: number[] };
  auc_per_number: { numbers: number[]; lr: number[]; rf: number[] };
  meta: { n_train_draws: number; n_test_draws: number; n_train_samples: number; n_test_samples: number };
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

// ─── Fase 6 — Séries Temporais ────────────────────────────────────────────────

export interface BackendTimeSeries {
  n_draws: number;
  error?: string;
  acf: { lags: number[]; values: number[]; confidence: number };
  pacf: { lags: number[]; values: number[]; confidence: number };
  ljung_box: { lags: number[]; statistics: number[]; p_values: number[] };
  markov: { numbers: number[]; p_given_appeared: number[]; p_given_not_appeared: number[]; base_rate: number };
  gaps: { bin_centers: number[]; observed: number[]; expected: number[]; ks_stat: number; ks_pval: number; mean_gap: number; expected_mean_gap: number };
  autocorr_per_number: { numbers: number[]; autocorr: number[] };
  sum_trend: { contests: number[]; sums: number[]; rolling_mean: number[]; theoretical_mean: number; overall_mean: number };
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

// ─── Fases adicionais ─────────────────────────────────────────────────────────

export interface BackendAdvancedModels {
  n_draws: number; n_train_draws: number; n_test_draws: number;
  feature_names: string[]; xgboost_available: boolean;
  model_comparison: { names: string[]; auc: number[]; brier: number[]; descriptions: string[] };
  roc_curves: Record<string, { fpr: number[]; tpr: number[]; auc: number }>;
  fi_xgboost: { names: string[]; values: number[] } | null;
  palette: Record<string, string>;
}

export interface AdvancedModelsPayload {
  n_draws: number; n_train_draws: number; n_test_draws: number;
  feature_names: string[]; xgboost_available: boolean;
  model_comparison: { names: string[]; auc: number[]; brier: number[]; descriptions: string[] };
  roc_traces: { name: string; fpr: number[]; tpr: number[]; auc: number; color: string }[];
  fi_xgboost: { names: string[]; values: number[] } | null;
}

export interface BackendRules {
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

export interface RulesPayload {
  n_draws: number;
  dbscan: BackendRules['dbscan'];
  apriori: BackendRules['apriori'];
}

export interface StatisticalTestsPayload {
  chi2: {
    statistic: number | null;
    p_value: number | null;
    dof: number | null;
    verdict: string;
    verdict_class: 'ok' | 'warning' | 'danger';
  };
  entropy: BackendStatisticalTests['entropy'] | null;
  runs: BackendStatisticalTests['runs']['sum_runs_test'] | null;
  zscores: {
    top_divergent: BackendStatisticalTests['zscores']['numbers'];
    n_significant: number;
    expected_significant_by_chance: number;
    expected_count: number;
    all_numbers: BackendStatisticalTests['zscores']['numbers'];
  };
  summary: {
    n_draws: number;
    overall_verdict: string;
    overall_class: 'ok' | 'warning' | 'danger';
  };
}
