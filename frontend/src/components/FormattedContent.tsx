import React from 'react';
import { Citation } from '../types/chat';

interface FormattedContentProps {
  content: string;
  citations?: Citation[];
  onSelectCitation?: (citation: Citation) => void;
  isTyping?: boolean;
}

function renderInlineFormatted(
  text: string,
  keyPrefix: string,
  citations?: Citation[],
  onSelectCitation?: (citation: Citation) => void
): React.ReactNode[] {
  const parts = text.split(/(\*\*.*?\*\*|`.*?`|\*.*?\*|\[\d+\])/g);

  return parts.map((part, index) => {
    const key = `${keyPrefix}-${index}`;

    const citeMatch = part.match(/^\[(\d+)\]$/);
    if (citeMatch && citations?.length) {
      const idx = Number(citeMatch[1]) - 1;
      const citation = citations[idx];
      if (citation && onSelectCitation) {
        return (
          <button
            key={key}
            type="button"
            className="inline-cite-btn"
            onClick={() => onSelectCitation(citation)}
            title={citation.document_title}
            aria-label={`مشاهده منبع شماره ${citeMatch[1]}: ${citation.document_title}`}
          >
            [{Number(citeMatch[1]).toLocaleString('fa-IR')}]
          </button>
        );
      }
    }

    if (part.startsWith('**') && part.endsWith('**') && part.length >= 4) {
      return (
        <strong key={key} className="font-bold">
          {part.slice(2, -2)}
        </strong>
      );
    }

    if (part.startsWith('`') && part.endsWith('`') && part.length >= 2) {
      return (
        <code key={key} className="inline-code">
          {part.slice(1, -1)}
        </code>
      );
    }

    if (part.startsWith('*') && part.endsWith('*') && part.length >= 2) {
      return <em key={key}>{part.slice(1, -1)}</em>;
    }

    return <React.Fragment key={key}>{part}</React.Fragment>;
  });
}

export const FormattedContent: React.FC<FormattedContentProps> = ({
  content,
  citations,
  onSelectCitation,
  isTyping = false,
}) => {
  if (!content) return null;

  const lines = content.split('\n');

  return (
    <div className="formatted-content">
      {lines.map((line, lineIdx) => {
        const isLastLine = lineIdx === lines.length - 1;
        const trimmed = line.trim();
        if (!trimmed) {
          return <div key={`empty-${lineIdx}`} className="line-spacer" />;
        }

        if (trimmed.startsWith('>')) {
          const quoteContent = trimmed.replace(/^>\s*/, '');
          return (
            <div key={`quote-${lineIdx}`} className="content-quote">
              {renderInlineFormatted(quoteContent, `q-${lineIdx}`, citations, onSelectCitation)}
              {isLastLine && isTyping && <span className="typing-cursor" />}
            </div>
          );
        }

        const listMatch = trimmed.match(/^([۰-۹\d]+[\.\)-]|\*|-)\s+(.*)$/);
        if (listMatch) {
          const bullet = listMatch[1];
          const rest = listMatch[2];
          return (
            <div key={`list-${lineIdx}`} className="content-list-item">
              <span className="content-bullet">{bullet}</span>
              <div className="content-list-body">
                {renderInlineFormatted(rest, `li-${lineIdx}`, citations, onSelectCitation)}
                {isLastLine && isTyping && <span className="typing-cursor" />}
              </div>
            </div>
          );
        }

        return (
          <p key={`p-${lineIdx}`}>
            {renderInlineFormatted(line, `p-${lineIdx}`, citations, onSelectCitation)}
            {isLastLine && isTyping && <span className="typing-cursor" />}
          </p>
        );
      })}
    </div>
  );
};
