import React from 'react';

interface FormattedContentProps {
  content: string;
  isTyping?: boolean;
}

/**
 * Parses markdown inline text (bold **text**, italic *text*, code `code`) safely into React elements.
 */
function renderInlineFormatted(text: string, keyPrefix: string): React.ReactNode[] {
  // Regex splitting by bold (**...**), code (`...`), or italic (*...*)
  const parts = text.split(/(\*\*.*?\*\*|`.*?`|\*.*?\*)/g);

  return parts.map((part, index) => {
    const key = `${keyPrefix}-${index}`;

    // Handle **bold**
    if (part.startsWith('**') && part.endsWith('**') && part.length >= 4) {
      const inner = part.slice(2, -2);
      return (
        <strong key={key} className="font-bold text-academic-950 dark:text-academic-50">
          {inner}
        </strong>
      );
    }

    // Handle incomplete trailing ** during typewriter streaming
    if (part.startsWith('**') && !part.endsWith('**')) {
      const inner = part.slice(2);
      return (
        <strong key={key} className="font-bold text-academic-950 dark:text-academic-50">
          {inner}
        </strong>
      );
    }

    // Handle `code`
    if (part.startsWith('`') && part.endsWith('`') && part.length >= 2) {
      const inner = part.slice(1, -1);
      return (
        <code
          key={key}
          className="px-1.5 py-0.5 rounded bg-academic-100 dark:bg-academic-800 text-navy-700 dark:text-navy-300 font-mono text-xs"
        >
          {inner}
        </code>
      );
    }

    // Handle *italic*
    if (part.startsWith('*') && part.endsWith('*') && part.length >= 2) {
      const inner = part.slice(1, -1);
      return (
        <em key={key} className="italic text-academic-800 dark:text-academic-200">
          {inner}
        </em>
      );
    }

    // Regular plain text
    return <React.Fragment key={key}>{part}</React.Fragment>;
  });
}

export const FormattedContent: React.FC<FormattedContentProps> = ({
  content,
  isTyping = false,
}) => {
  if (!content) return null;

  const lines = content.split('\n');

  return (
    <div className="space-y-2 text-sm text-academic-800 dark:text-academic-200 leading-relaxed">
      {lines.map((line, lineIdx) => {
        const isLastLine = lineIdx === lines.length - 1;
        const trimmed = line.trim();

        // Empty line spacer
        if (!trimmed) {
          return <div key={`empty-${lineIdx}`} className="h-1.5" />;
        }

        // Blockquote (lines starting with >)
        if (trimmed.startsWith('>')) {
          const quoteContent = trimmed.replace(/^>\s*/, '');
          return (
            <div
              key={`quote-${lineIdx}`}
              className="my-2 p-3 rounded-lg bg-academic-100/70 dark:bg-academic-800/50 border-r-3 border-navy-600 dark:border-navy-400 text-xs text-academic-700 dark:text-academic-300 italic"
            >
              {renderInlineFormatted(quoteContent, `q-${lineIdx}`)}
              {isLastLine && isTyping && (
                <span className="inline-block w-1.5 h-3.5 bg-navy-600 ml-1 animate-pulse align-middle" />
              )}
            </div>
          );
        }

        // List items starting with numbers (1. or ۱.) or bullet (- or *)
        const listMatch = trimmed.match(/^([۰-۹\d]+[\.\)-]|\*|-)\s+(.*)$/);
        if (listMatch) {
          const bullet = listMatch[1];
          const rest = listMatch[2];
          return (
            <div key={`list-${lineIdx}`} className="flex items-start gap-2 pr-1 my-1">
              <span className="font-semibold text-navy-600 dark:text-navy-400 shrink-0 select-none">
                {bullet}
              </span>
              <div className="flex-1">
                {renderInlineFormatted(rest, `li-${lineIdx}`)}
                {isLastLine && isTyping && (
                  <span className="inline-block w-1.5 h-3.5 bg-navy-600 ml-1 animate-pulse align-middle" />
                )}
              </div>
            </div>
          );
        }

        // Regular paragraph line
        return (
          <p key={`p-${lineIdx}`} className="leading-relaxed">
            {renderInlineFormatted(line, `p-${lineIdx}`)}
            {isLastLine && isTyping && (
              <span className="inline-block w-1.5 h-3.5 bg-navy-600 ml-1 animate-pulse align-middle" />
            )}
          </p>
        );
      })}
    </div>
  );
};
