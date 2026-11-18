import { useState, useEffect, useRef } from 'react';

export function useTypewriter(
  fullText: string,
  shouldAnimate: boolean = true,
  speedMs: number = 8,
  onComplete?: () => void
) {
  const [displayedText, setDisplayedText] = useState(() => (shouldAnimate ? '' : fullText));
  const [isTyping, setIsTyping] = useState(shouldAnimate);
  const onCompleteRef = useRef(onComplete);

  // Keep latest onComplete callback in ref without re-triggering effect
  useEffect(() => {
    onCompleteRef.current = onComplete;
  }, [onComplete]);

  useEffect(() => {
    if (!shouldAnimate || !fullText) {
      setDisplayedText(fullText);
      setIsTyping(false);
      return;
    }

    setDisplayedText('');
    setIsTyping(true);
    let currentIndex = 0;

    const interval = setInterval(() => {
      currentIndex += 4; // Stream 4 characters per tick for smooth Persian reading
      if (currentIndex >= fullText.length) {
        setDisplayedText(fullText);
        setIsTyping(false);
        clearInterval(interval);
        if (onCompleteRef.current) {
          onCompleteRef.current();
        }
      } else {
        setDisplayedText(fullText.slice(0, currentIndex));
      }
    }, speedMs);

    return () => clearInterval(interval);
  }, [fullText, shouldAnimate, speedMs]);

  return { displayedText: shouldAnimate ? displayedText : fullText, isTyping };
}
