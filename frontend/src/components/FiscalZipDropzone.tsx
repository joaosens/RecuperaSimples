"use client";

import { useRef, useState } from "react";
import { FileArchive, UploadCloud, X, Sparkles } from "lucide-react";

interface FiscalZipDropzoneProps {
  files: File[];
  onFilesChange: (files: File[]) => void;
  onRunSample: (slug: "drogaria" | "autopecas" | "bebidas") => void;
  loadingSampleSlug: string | null;
  disabled?: boolean;
}

export function FiscalZipDropzone({
  files,
  onFilesChange,
  onRunSample,
  loadingSampleSlug,
  disabled = false,
}: FiscalZipDropzoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const acceptFiles = (incoming: FileList | null) => {
    if (!incoming) return;
    const valid = Array.from(incoming).filter((file) => {
      const lower = file.name.toLowerCase();
      return lower.endsWith(".zip") || lower.endsWith(".xml");
    });
    if (valid.length > 0) {
      onFilesChange(valid);
    }
  };

  return (
    <div className="space-y-4">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          if (!disabled) setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          if (!disabled) acceptFiles(e.dataTransfer.files);
        }}
        onClick={() => !disabled && inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if ((e.key === "Enter" || e.key === " ") && !disabled) {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
        className={`cursor-pointer rounded-xl border-2 border-dashed p-6 text-center transition ${
          isDragging
            ? "border-emerald-500 bg-emerald-50/70"
            : files.length > 0
            ? "border-emerald-400 bg-emerald-50/40"
            : "border-slate-300 bg-slate-50/70 hover:border-indigo-400 hover:bg-indigo-50/30"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".zip,.xml"
          className="hidden"
          onChange={(e) => acceptFiles(e.target.files)}
        />

        <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-white shadow-sm ring-1 ring-slate-200">
          {files.length > 0 ? (
            <FileArchive className="h-5 w-5 text-emerald-600" />
          ) : (
            <UploadCloud className="h-5 w-5 text-indigo-600" />
          )}
        </div>

        {files.length === 0 ? (
          <>
            <p className="mt-3 text-sm font-semibold text-slate-800">
              Arraste um arquivo <span className="font-mono text-indigo-700">.ZIP</span> ou múltiplos{" "}
              <span className="font-mono text-indigo-700">.XML</span> (NF-e 55 / NFC-e 65)
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Suporta XMLs de Cancelamento (110111) no mesmo lote • Proteção contra Zip Bomb e XXE ativa
            </p>
          </>
        ) : (
          <div className="mt-3 flex flex-col items-center gap-2">
            <p className="text-sm font-semibold text-emerald-800 tabular-nums">
              {files.length} {files.length === 1 ? "arquivo selecionado" : "arquivos selecionados"}
            </p>
            <div className="flex flex-wrap justify-center gap-1.5">
              {files.slice(0, 4).map((f) => (
                <span
                  key={f.name}
                  className="rounded-md bg-white px-2 py-0.5 font-mono text-xs text-slate-700 ring-1 ring-slate-200"
                >
                  {f.name}
                </span>
              ))}
              {files.length > 4 && (
                <span className="rounded-md bg-white px-2 py-0.5 text-xs text-slate-600 ring-1 ring-slate-200">
                  +{files.length - 4} arquivos
                </span>
              )}
            </div>
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                onFilesChange([]);
              }}
              className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-rose-600"
            >
              <X className="h-3.5 w-3.5" />
              Limpar seleção
            </button>
          </div>
        )}
      </div>

      {/* Botões rápidos de 1 clique com lotes SEFAZ reais */}
      <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
        <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-slate-700">
          <Sparkles className="h-3.5 w-3.5 text-emerald-600" />
          Não está com um XML agora? Teste em 1 clique com lotes SEFAZ reais:
        </div>
        <div className="grid gap-2 sm:grid-cols-3">
          <button
            type="button"
            disabled={disabled || loadingSampleSlug !== null}
            onClick={() => onRunSample("drogaria")}
            className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-left text-xs font-semibold text-slate-800 shadow-sm transition hover:border-emerald-400 hover:bg-emerald-50/40 disabled:opacity-50"
          >
            {loadingSampleSlug === "drogaria" ? (
              "Auditando 35 NFC-es..."
            ) : (
              <>
                <span className="block text-emerald-700">Testar Agora: Drogaria</span>
                <span className="font-normal text-slate-500">35 NFC-es (2 canceladas)</span>
              </>
            )}
          </button>

          <button
            type="button"
            disabled={disabled || loadingSampleSlug !== null}
            onClick={() => onRunSample("autopecas")}
            className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-left text-xs font-semibold text-slate-800 shadow-sm transition hover:border-emerald-400 hover:bg-emerald-50/40 disabled:opacity-50"
          >
            {loadingSampleSlug === "autopecas" ? (
              "Auditando 25 XMLs..."
            ) : (
              <>
                <span className="block text-indigo-700">Testar Agora: Autopeças</span>
                <span className="font-normal text-slate-500">25 XMLs (Monofásico + ICMS-ST)</span>
              </>
            )}
          </button>

          <button
            type="button"
            disabled={disabled || loadingSampleSlug !== null}
            onClick={() => onRunSample("bebidas")}
            className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-left text-xs font-semibold text-slate-800 shadow-sm transition hover:border-emerald-400 hover:bg-emerald-50/40 disabled:opacity-50"
          >
            {loadingSampleSlug === "bebidas" ? (
              "Auditando 30 NFC-es..."
            ) : (
              <>
                <span className="block text-slate-800">Testar Agora: Distribuidora de Bebidas</span>
                <span className="font-normal text-slate-500">30 NFC-es (Cervejas/Refri)</span>
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
