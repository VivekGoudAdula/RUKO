import { useEffect, useMemo, useState, type ReactElement } from 'react';
import { Link } from 'react-router-dom';
import { API_BASE_URL } from '@/config/appConfig';

interface ConfusionSummary {
  tp: number;
  tn: number;
  fp: number;
  fn: number;
  precision: number;
  recall: number;
  f1: number;
  accuracy: number;
  fpr: number;
  fnr: number;
}

interface TranscriptMetrics {
  counts: {
    total_cases: number;
    suspected_scam: number;
    genuine: number;
    ambiguous: number;
  };
  sense_elevated_or_high: ConfusionSummary;
  sense_high_only: ConfusionSummary;
  keyword_baseline: ConfusionSummary;
  per_language: Record<string, { total: number; tp: number; tn: number; fp: number; fn: number }>;
  latency_ms: {
    cold_first_segment_ms: number;
    warm_median_ms: number;
    warm_p95_ms: number;
    max_ms: number;
  };
}

interface AudioMetrics {
  evaluated_at_utc: string;
  speech_source: string;
  languages_tested: string[];
  untested_audio_languages: string[];
  total_samples: number;
  empty_recognitions: number;
  mean_wer_en: number | null;
  mean_stt_ms: number;
  mean_sense_ms: number;
}

interface CaseResult {
  case_id: string;
  language: string;
  category: string;
  ground_truth: string;
  text_preview: string;
  actual_level: string;
  risk_score: number;
  signals: string[];
  processing_ms: number;
}

interface EvaluationSummaryResponse {
  status: 'not_run' | 'ready';
  message?: string;
  transcript_metrics: TranscriptMetrics | null;
  audio_metrics: AudioMetrics | null;
  case_results: CaseResult[];
  verification?: Record<string, unknown> | null;
}

export function EvaluationLabPage(): ReactElement {
  const [data, setData] = useState<EvaluationSummaryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [langFilter, setLangFilter] = useState<string>('all');
  const [levelFilter, setLevelFilter] = useState<string>('all');

  useEffect(() => {
    let active = true;
    fetch(`${API_BASE_URL}/evaluation/summary`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${String(res.status)}`);
        return res.json() as Promise<EvaluationSummaryResponse>;
      })
      .then((payload) => {
        if (active) setData(payload);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : 'Failed to load evaluation summary');
      });
    return () => {
      active = false;
    };
  }, []);

  const filteredCases = useMemo(() => {
    if (!data?.case_results) return [];
    return data.case_results.filter((c) => {
      if (langFilter !== 'all' && c.language !== langFilter) return false;
      if (levelFilter !== 'all' && c.actual_level !== levelFilter) return false;
      return true;
    });
  }, [data, langFilter, levelFilter]);

  return (
    <main className="min-h-screen bg-background text-text-primary px-4 py-8">
      <div className="max-w-5xl mx-auto space-y-6">
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-border pb-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-text-secondary">
              Module 10 · Ruko Evaluation Lab
            </p>
            <h1 className="text-2xl font-bold text-text-primary">Reproducible Benchmark &amp; Verification</h1>
          </div>
          <Link
            to="/system"
            className="px-4 py-2 rounded-lg border border-border bg-surface text-sm font-medium text-text-primary hover:bg-surface-muted"
          >
            Back to System Status
          </Link>
        </header>

        {error && (
          <div role="alert" className="p-4 rounded-xl border border-red-300 bg-red-50 text-red-900 text-sm">
            Unable to load evaluation artifacts: {error}
          </div>
        )}

        {!data && !error && (
          <div role="status" className="p-6 rounded-xl border border-border bg-surface text-text-secondary">
            Loading evaluation artifacts…
          </div>
        )}

        {data?.status === 'not_run' && (
          <section className="p-6 rounded-xl border border-amber-300 bg-amber-50 text-amber-950 space-y-2">
            <h2 className="text-lg font-semibold">Evaluation not yet run</h2>
            <p className="text-sm">{data.message}</p>
          </section>
        )}

        {data?.status === 'ready' && data.transcript_metrics && (
          <>
            <section className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-5 rounded-xl border border-border bg-surface space-y-3">
                <h2 className="text-base font-semibold">
                  Ruko Sense ({data.transcript_metrics.counts.suspected_scam + data.transcript_metrics.counts.genuine} decisive scenarios)
                </h2>
                <div className="grid grid-cols-3 gap-3 text-sm">
                  <div>
                    <div className="text-text-secondary">Precision</div>
                    <div className="text-lg font-bold">{(data.transcript_metrics.sense_elevated_or_high.precision * 100).toFixed(1)}%</div>
                  </div>
                  <div>
                    <div className="text-text-secondary">Recall</div>
                    <div className="text-lg font-bold">{(data.transcript_metrics.sense_elevated_or_high.recall * 100).toFixed(1)}%</div>
                  </div>
                  <div>
                    <div className="text-text-secondary">F1 Score</div>
                    <div className="text-lg font-bold">{(data.transcript_metrics.sense_elevated_or_high.f1 * 100).toFixed(1)}%</div>
                  </div>
                  <div>
                    <div className="text-text-secondary">False Positive Rate</div>
                    <div className="font-semibold">{(data.transcript_metrics.sense_elevated_or_high.fpr * 100).toFixed(1)}%</div>
                  </div>
                  <div>
                    <div className="text-text-secondary">False Negative Rate</div>
                    <div className="font-semibold">{(data.transcript_metrics.sense_elevated_or_high.fnr * 100).toFixed(1)}%</div>
                  </div>
                  <div>
                    <div className="text-text-secondary">Warm Latency (med / p95)</div>
                    <div className="font-semibold">
                      {data.transcript_metrics.latency_ms.warm_median_ms} / {data.transcript_metrics.latency_ms.warm_p95_ms} ms
                    </div>
                  </div>
                </div>
              </div>

              <div className="p-5 rounded-xl border border-border bg-surface space-y-3">
                <h2 className="text-base font-semibold">Keyword-Only Baseline Comparison</h2>
                <div className="grid grid-cols-3 gap-3 text-sm">
                  <div>
                    <div className="text-text-secondary">Precision</div>
                    <div className="text-lg font-bold">{(data.transcript_metrics.keyword_baseline.precision * 100).toFixed(1)}%</div>
                  </div>
                  <div>
                    <div className="text-text-secondary">Recall</div>
                    <div className="text-lg font-bold">{(data.transcript_metrics.keyword_baseline.recall * 100).toFixed(1)}%</div>
                  </div>
                  <div>
                    <div className="text-text-secondary">F1 Score</div>
                    <div className="text-lg font-bold">{(data.transcript_metrics.keyword_baseline.f1 * 100).toFixed(1)}%</div>
                  </div>
                  <div>
                    <div className="text-text-secondary">TP / TN</div>
                    <div className="font-semibold">
                      {data.transcript_metrics.keyword_baseline.tp} / {data.transcript_metrics.keyword_baseline.tn}
                    </div>
                  </div>
                  <div>
                    <div className="text-text-secondary">FP / FN</div>
                    <div className="font-semibold">
                      {data.transcript_metrics.keyword_baseline.fp} / {data.transcript_metrics.keyword_baseline.fn}
                    </div>
                  </div>
                  <div>
                    <div className="text-text-secondary">Ambiguous Cases</div>
                    <div className="font-semibold">{data.transcript_metrics.counts.ambiguous}</div>
                  </div>
                </div>
              </div>
            </section>

            {data.audio_metrics && (
              <section className="p-5 rounded-xl border border-border bg-surface space-y-3">
                <h2 className="text-base font-semibold">
                  End-to-End Spoken Audio Pipeline ({data.audio_metrics.total_samples} synthetic TTS WAV samples)
                </h2>
                <p className="text-xs text-text-secondary">
                  Source: {data.audio_metrics.speech_source} · Tested: {data.audio_metrics.languages_tested.join(', ')} · Untested audio languages: {data.audio_metrics.untested_audio_languages.join(', ')}
                </p>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
                  <div>
                    <div className="text-text-secondary">Mean English WER</div>
                    <div className="font-bold">
                      {data.audio_metrics.mean_wer_en !== null
                        ? `${(data.audio_metrics.mean_wer_en * 100).toFixed(1)}%`
                        : 'N/A'}
                    </div>
                  </div>
                  <div>
                    <div className="text-text-secondary">Mean STT Latency</div>
                    <div className="font-bold">{data.audio_metrics.mean_stt_ms} ms</div>
                  </div>
                  <div>
                    <div className="text-text-secondary">Mean Sense Latency</div>
                    <div className="font-bold">{data.audio_metrics.mean_sense_ms} ms</div>
                  </div>
                  <div>
                    <div className="text-text-secondary">Empty Recognitions</div>
                    <div className="font-bold">{data.audio_metrics.empty_recognitions}</div>
                  </div>
                </div>
              </section>
            )}

            <section className="p-5 rounded-xl border border-border bg-surface space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-base font-semibold">Case Inspection ({filteredCases.length})</h2>
                <div className="flex flex-wrap gap-2 text-sm">
                  <select
                    aria-label="Filter by language"
                    value={langFilter}
                    onChange={(e) => {
                      setLangFilter(e.target.value);
                    }}
                    className="px-3 py-1.5 rounded-lg border border-border bg-background"
                  >
                    <option value="all">All languages</option>
                    <option value="en">English (en)</option>
                    <option value="hi">Hindi (hi)</option>
                    <option value="te">Telugu (te)</option>
                    <option value="ta">Tamil (ta)</option>
                    <option value="bn">Bengali (bn)</option>
                  </select>
                  <select
                    aria-label="Filter by risk level"
                    value={levelFilter}
                    onChange={(e) => {
                      setLevelFilter(e.target.value);
                    }}
                    className="px-3 py-1.5 rounded-lg border border-border bg-background"
                  >
                    <option value="all">All levels</option>
                    <option value="high">high</option>
                    <option value="elevated">elevated</option>
                    <option value="uncertain">uncertain</option>
                    <option value="low">low</option>
                  </select>
                </div>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm border-collapse">
                  <thead>
                    <tr className="border-b border-border text-text-secondary">
                      <th className="py-2 pr-3">Case</th>
                      <th className="py-2 pr-3">Lang</th>
                      <th className="py-2 pr-3">Ground Truth</th>
                      <th className="py-2 pr-3">Score / Level</th>
                      <th className="py-2 pr-3">Category</th>
                      <th className="py-2">Latency</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredCases.slice(0, 50).map((c) => (
                      <tr key={c.case_id} className="border-b border-border/60">
                        <td className="py-2 pr-3 font-mono text-xs">{c.case_id}</td>
                        <td className="py-2 pr-3">{c.language}</td>
                        <td className="py-2 pr-3">{c.ground_truth}</td>
                        <td className="py-2 pr-3 font-semibold">
                          {c.risk_score} ({c.actual_level})
                        </td>
                        <td className="py-2 pr-3">{c.category}</td>
                        <td className="py-2">{c.processing_ms} ms</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        )}
      </div>
    </main>
  );
}
