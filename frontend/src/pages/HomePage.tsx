import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  Compass,
  Map,
  Wallet,
  Users,
  FileText,
  CheckSquare,
  Calendar,
  Image as ImageIcon,
  Sun,
  Search,
  Sparkles,
  ArrowRight,
  Bot,
} from 'lucide-react';
import { api } from '../api/client';
import type { AssistantAskResponse, AssistantStatusResponse, KnowledgeSearchResult, Trip } from '../types';

export const HomePage: React.FC = () => {
  const [query, setQuery] = useState('');
  const [searching, setSearching] = useState(false);
  const [ragResults, setRagResults] = useState<KnowledgeSearchResult[]>([]);
  const [ragMode, setRagMode] = useState<string>('');
  const [trips, setTrips] = useState<Trip[]>([]);

  const [aiQuestion, setAiQuestion] = useState('');
  const [aiLoading, setAiLoading] = useState(false);
  const [aiResponse, setAiResponse] = useState<AssistantAskResponse | null>(null);
  const [aiStatus, setAiStatus] = useState<AssistantStatusResponse | null>(null);
  const [aiError, setAiError] = useState('');

  useEffect(() => {
    api.getTrips().then(setTrips).catch(() => {});
  }, []);

  useEffect(() => {
    api.getAssistantStatus().then(setAiStatus).catch(() => {});
  }, []);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim().length < 2) return;
    setSearching(true);
    try {
      const res = await api.searchKnowledge(query.trim(), 5);
      setRagResults(res.results);
      setRagMode(res.mode);
    } finally {
      setSearching(false);
    }
  };

  const handleAskAi = async (e: React.FormEvent) => {
    e.preventDefault();
    if (aiQuestion.trim().length < 2) return;
    setAiLoading(true);
    setAiError('');
    try {
      const res = await api.askAssistant({ question: aiQuestion.trim(), top_k: 4 });
      setAiResponse(res);
    } catch (err) {
      setAiError(err instanceof Error ? err.message : 'Assistant request failed.');
    } finally {
      setAiLoading(false);
    }
  };

  const modules = [
    { to: '/explore', title: 'Destination Explorer', desc: 'Browse all 75 verified Maharashtra destinations by category, district & region.', icon: Compass, color: 'bg-orange-50 text-orange-700' },
    { to: '/planner', title: 'Smart Trip Planner', desc: 'Plan day-wise itineraries from any city, town, or village in India.', icon: Map, color: 'bg-emerald-50 text-emerald-700' },
    { to: '/budget', title: 'Budget Calculator', desc: '6-category cost breakdown distinguishing verified fees from estimates.', icon: Wallet, color: 'bg-blue-50 text-blue-700' },
    { to: '/expenses', title: 'Group Expense Splitter', desc: 'Equal & custom splitting, net balances, and simplified settlements.', icon: Users, color: 'bg-violet-50 text-violet-700' },
    { to: '/trips', title: 'My Trips', desc: 'Manage upcoming & completed trips, edit, duplicate, or review history.', icon: Calendar, color: 'bg-amber-50 text-amber-700' },
    { to: '/checklists', title: 'Travel Checklists', desc: 'Category-aware packing templates and custom checklist tracking.', icon: CheckSquare, color: 'bg-teal-50 text-teal-700' },
    { to: '/calendar', title: 'Travel Calendar', desc: 'Visual trip schedule with overlap detection across saved trips.', icon: Calendar, color: 'bg-indigo-50 text-indigo-700' },
    { to: '/gallery', title: 'Destination Gallery', desc: 'Attributed Wikimedia Commons photos & clean SVG fallbacks.', icon: ImageIcon, color: 'bg-rose-50 text-rose-700' },
    { to: '/best-time', title: 'Best Time to Visit', desc: 'Month-wise seasonal guidance and regional festival highlights.', icon: Sun, color: 'bg-yellow-50 text-yellow-700' },
    { to: '/reports', title: 'PDF Travel Reports', desc: 'Download complete A4 trip dossiers with itinerary, budget & sources.', icon: FileText, color: 'bg-slate-100 text-slate-700' },
  ];

  return (
    <div className="space-y-8">
      {/* Hero + Smart Knowledge Search */}
      <section className="rounded-3xl bg-gradient-to-br from-slate-900 via-slate-800 to-saffron-900 text-white p-6 sm:p-10 shadow-lg">
        <div className="max-w-3xl">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 text-saffron-100 text-xs font-medium mb-4">
            <Sparkles className="w-3.5 h-3.5" />
            75 Unique Maharashtra Destinations • Verified Official Sources
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight">
            Discover Maharashtra. Plan Smarter Trips.
          </h1>
          <p className="mt-3 text-slate-200 text-sm sm:text-base leading-relaxed">
            Explore Sahyadri forts, UNESCO rock-cut caves, Konkan beaches, tiger reserves, and hill stations.
            Build conflict-free itineraries, calculate transparent budgets, split group expenses, and export PDF dossiers.
          </p>

          <form onSubmit={handleSearch} className="mt-6 flex flex-col sm:flex-row gap-2.5">
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Ask knowledge base: e.g. 'UNESCO Buddhist murals', 'tiger safari Vidarbha', 'sea fort Malvan'..."
                className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-white text-slate-900 text-sm placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-saffron-500"
              />
            </div>
            <button
              type="submit"
              disabled={searching}
              className="px-5 py-2.5 rounded-xl bg-saffron-600 hover:bg-saffron-500 text-white font-semibold text-sm transition-colors disabled:opacity-60"
            >
              {searching ? 'Searching...' : 'Smart Search'}
            </button>
          </form>

          {ragResults.length > 0 && (
            <div className="mt-5 bg-white/10 backdrop-blur rounded-2xl p-4 border border-white/15 space-y-2.5">
              <div className="flex items-center justify-between text-xs text-slate-300">
                <span>Top Knowledge Matches</span>
                <span className="px-2 py-0.5 rounded bg-white/10">Engine: {ragMode}</span>
              </div>
              {ragResults.map((r) => (
                <Link
                  key={r.id}
                  to={`/explore/${r.destination_id}`}
                  className="block rounded-xl bg-white/95 text-slate-900 p-3 hover:bg-white transition-colors"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-sm">{r.title}</span>
                    <span className="text-xs text-saffron-700 font-medium">Match {(r.score * 100).toFixed(0)}% →</span>
                  </div>
                  <p className="text-xs text-slate-600 mt-1 line-clamp-2">{r.snippet}</p>
                </Link>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Quick Stats */}
      <section className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="bg-white rounded-2xl p-4 border border-slate-200">
          <div className="text-2xl font-bold text-slate-900">75</div>
          <div className="text-xs text-slate-500 mt-0.5">Curated Destinations</div>
        </div>
        <div className="bg-white rounded-2xl p-4 border border-slate-200">
          <div className="text-2xl font-bold text-slate-900">9</div>
          <div className="text-xs text-slate-500 mt-0.5">Tourism Categories</div>
        </div>
        <div className="bg-white rounded-2xl p-4 border border-slate-200">
          <div className="text-2xl font-bold text-saffron-600">{trips.length}</div>
          <div className="text-xs text-slate-500 mt-0.5">Saved Trips</div>
        </div>
        <div className="bg-white rounded-2xl p-4 border border-slate-200">
          <div className="text-2xl font-bold text-sahyadri-700">14</div>
          <div className="text-xs text-slate-500 mt-0.5">Official Govt/UNESCO Sources</div>
        </div>
      </section>

      {/* AI Travel Assistant (Chunked RAG + LangChain + LangGraph + Google Gemini) */}
      <section className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-saffron-50 text-saffron-600 flex items-center justify-center">
              <Bot className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900">AI Travel Assistant</h2>
              <p className="text-xs text-slate-500">
                Grounded Q&amp;A powered by Chunked RAG, LangChain, LangGraph &amp; Google Gemini
              </p>
            </div>
          </div>
          {aiStatus && (
            <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
              <span className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 font-medium">
                Chunks: {aiStatus.chunks_count}
              </span>
              <span
                className={`px-2 py-0.5 rounded-full font-medium ${
                  aiStatus.gemini.available
                    ? 'bg-emerald-50 text-emerald-700'
                    : 'bg-amber-50 text-amber-700'
                }`}
              >
                {aiStatus.gemini.available
                  ? `Gemini: ${aiStatus.gemini.configured_model}`
                  : 'Gemini unavailable (Grounded fallback)'}
              </span>
            </div>
          )}
        </div>

        <form onSubmit={handleAskAi} className="flex flex-col sm:flex-row gap-2.5">
          <input
            type="text"
            value={aiQuestion}
            onChange={(e) => setAiQuestion(e.target.value)}
            placeholder="Ask a travel question, e.g. 'Weather in Pune' or 'Tell me about Ajanta Caves'"
            className="flex-1 px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-saffron-500"
          />
          <button
            type="submit"
            disabled={aiLoading}
            className="px-5 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 disabled:opacity-60 text-white font-semibold text-sm transition-colors"
          >
            {aiLoading ? 'Thinking...' : 'Ask AI'}
          </button>
        </form>

        {aiError && (
          <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs">{aiError}</div>
        )}

        {aiResponse && (
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
              <span>
                Workflow: {aiResponse.workflow_steps.join(' → ')} • Engine: {aiResponse.mode}
              </span>
              <span className="px-2 py-0.5 rounded bg-white border border-slate-200 font-medium text-slate-700">
                {aiResponse.mode === 'live_weather'
                  ? 'Live Weather • Open-Meteo'
                  : aiResponse.mode === 'weather_clarification'
                    ? 'Location Required'
                    : aiResponse.mode === 'weather_unavailable'
                      ? 'Weather Unavailable'
                      : aiResponse.mode === 'direct_response'
                        ? 'Conversational Response'
                        : aiResponse.llm_used
                          ? aiResponse.sources.length > 0
                            ? `RAG + ${aiResponse.model}`
                            : `General AI Response: ${aiResponse.model}`
                          : aiResponse.sources.length > 0
                            ? 'Grounded Retrieval Summary'
                            : 'Knowledge Unavailable'}
              </span>
            </div>
            <div className="text-sm text-slate-800 leading-relaxed break-words">
  <ReactMarkdown
    remarkPlugins={[remarkGfm]}
    components={{
      h1: ({ children }) => (
        <h1 className="text-xl font-bold text-slate-900 mt-5 mb-3">
          {children}
        </h1>
      ),

      h2: ({ children }) => (
        <h2 className="text-lg font-bold text-slate-900 mt-4 mb-2">
          {children}
        </h2>
      ),

      h3: ({ children }) => (
        <h3 className="text-base font-semibold text-slate-900 mt-3 mb-2">
          {children}
        </h3>
      ),

      p: ({ children }) => (
        <p className="mb-3 whitespace-pre-line">
          {children}
        </p>
      ),

      ul: ({ children }) => (
        <ul className="list-disc pl-6 mb-3 space-y-1">
          {children}
        </ul>
      ),

      ol: ({ children }) => (
        <ol className="list-decimal pl-6 mb-3 space-y-1">
          {children}
        </ol>
      ),

      li: ({ children }) => (
        <li className="pl-1">
          {children}
        </li>
      ),

      strong: ({ children }) => (
        <strong className="font-bold text-slate-900">
          {children}
        </strong>
      ),

      blockquote: ({ children }) => (
        <blockquote className="border-l-4 border-saffron-500 bg-amber-50 pl-4 py-2 my-3">
          {children}
        </blockquote>
      ),

      table: ({ children }) => (
        <div className="overflow-x-auto my-4">
          <table className="w-full border-collapse border border-slate-300 text-sm">
            {children}
          </table>
        </div>
      ),

      th: ({ children }) => (
        <th className="border border-slate-300 bg-slate-100 p-2 text-left font-semibold">
          {children}
        </th>
      ),

      td: ({ children }) => (
        <td className="border border-slate-300 p-2">
          {children}
        </td>
      ),

      hr: () => (
        <hr className="my-4 border-slate-200" />
      ),

      a: ({ children, href }) => (
        <a
          href={href}
          target="_blank"
          rel="noopener noreferrer"
          className="text-blue-700 underline"
        >
          {children}
        </a>
      ),
    }}
  >
    {aiResponse.answer}
  </ReactMarkdown>
</div>
            {aiResponse.sources.length > 0 && (
  <div className="pt-2 border-t border-slate-200 grid sm:grid-cols-2 gap-2">

    <div className="sm:col-span-2">
      <h3 className="text-sm font-semibold text-slate-900">
        Retrieved Knowledge Base References
      </h3>

      <p className="text-xs text-slate-500 mt-1">
        These records were retrieved from the MahaYatra
        knowledge base and may support the response.
      </p>
    </div>

    {aiResponse.sources.map((src) => (
                  <Link
                    key={src.chunk_id}
                    to={`/explore/${src.destination_id}`}
                    className="p-2.5 rounded-lg bg-white border border-slate-200 hover:border-saffron-300 transition-colors"
                  >
                    <div className="flex items-center justify-between text-xs font-semibold text-slate-900">
                      <span>{src.title}</span>
                      <span className="text-saffron-700">{(src.score * 100).toFixed(0)}%</span>
                    </div>
                    <p className="text-[11px] text-slate-500 mt-0.5 line-clamp-2">{src.snippet}</p>
                  </Link>
                ))}
              </div>
            )}
          </div>
        )}
      </section>

      {/* All Modules Grid */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold text-slate-900">Platform Modules</h2>
          <Link to="/planner" className="text-sm font-semibold text-saffron-700 hover:underline flex items-center gap-1">
            Start Planning <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {modules.map(({ to, title, desc, icon: Icon, color }) => (
            <Link
              key={to}
              to={to}
              className="group bg-white rounded-2xl p-5 border border-slate-200 hover:border-saffron-300 hover:shadow-md transition-all flex items-start gap-4"
            >
              <div className={`w-11 h-11 rounded-xl flex items-center justify-center shrink-0 ${color}`}>
                <Icon className="w-5 h-5" />
              </div>
              <div>
                <h3 className="font-bold text-slate-900 group-hover:text-saffron-700 transition-colors">{title}</h3>
                <p className="text-xs text-slate-600 mt-1 leading-relaxed">{desc}</p>
              </div>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
};
