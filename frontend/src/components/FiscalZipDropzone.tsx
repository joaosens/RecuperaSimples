"use client";

import { useRef, useState } from "react";
import { FileArchive, UploadCloud, X } from "lucide-react";

interface FiscalZipDropzoneProps {
  files: File[];
  onFilesChange: (files: File[]) => void;
  disabled?: boolean;
}

export function FiscalZipDropzone({
  files,
  onFilesChange,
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
  );
}
