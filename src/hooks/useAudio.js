import { useState, useRef, useCallback, useEffect } from 'react'

export function useAudio() {
  const [isListening, setIsListening]   = useState(false)
  const [transcript, setTranscript]     = useState('')
  const [interim, setInterim]           = useState('')
  const [volume, setVolume]             = useState(0)
  const [error, setError]               = useState(null)

  const recognitionRef = useRef(null)
  const audioCtxRef    = useRef(null)
  const analyserRef    = useRef(null)
  const streamRef      = useRef(null)
  const animRef        = useRef(null)
  const listeningRef   = useRef(false) // ref pour les callbacks async

  // ── Analyser le volume micro en temps réel ──
  const startVolumeAnalyser = useCallback((stream) => {
    try {
      streamRef.current = stream
      audioCtxRef.current = new (window.AudioContext || window.webkitAudioContext)()
      analyserRef.current = audioCtxRef.current.createAnalyser()
      analyserRef.current.fftSize = 256
      const source = audioCtxRef.current.createMediaStreamSource(stream)
      source.connect(analyserRef.current)

      const draw = () => {
        if (!analyserRef.current) return
        const data = new Uint8Array(analyserRef.current.frequencyBinCount)
        analyserRef.current.getByteFrequencyData(data)
        const avg = data.reduce((a, b) => a + b, 0) / data.length
        setVolume(Math.min(100, avg * 2.8))
        animRef.current = requestAnimationFrame(draw)
      }
      draw()
    } catch (e) {
      console.warn('Volume analyser error', e)
    }
  }, [])

  const stopVolumeAnalyser = useCallback(() => {
    if (animRef.current) cancelAnimationFrame(animRef.current)
    if (audioCtxRef.current) {
      try { audioCtxRef.current.close() } catch (e) {}
      audioCtxRef.current = null
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(t => t.stop())
      streamRef.current = null
    }
    analyserRef.current = null
    setVolume(0)
  }, [])

  // ── Démarrer la reconnaissance ──
  const startRecognition = useCallback(() => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SR) {
      setError('Navigateur non supporté. Utilise Chrome.')
      return
    }

    const rec = new SR()
    rec.lang = 'fr-FR'
    rec.continuous = false
    rec.interimResults = true
    rec.maxAlternatives = 3
    recognitionRef.current = rec

    rec.onresult = (e) => {
      let interimText = ''
      let finalText = ''
      for (let i = e.resultIndex; i < e.results.length; i++) {
        if (e.results[i].isFinal) {
          // Prendre la meilleure alternative
          let best = e.results[i][0]
          for (let j = 1; j < e.results[i].length; j++) {
            if (e.results[i][j].confidence > best.confidence) best = e.results[i][j]
          }
          finalText += best.transcript
        } else {
          interimText += e.results[i][0].transcript
        }
      }
      if (finalText) {
        setTranscript(prev => prev ? prev + ' ' + finalText.trim() : finalText.trim())
        setInterim('')
      }
      if (interimText) setInterim(interimText)
    }

    rec.onend = () => {
      // Relance automatique si toujours en écoute
      if (listeningRef.current) {
        setTimeout(() => {
          if (listeningRef.current) {
            try { rec.start() } catch (e) {}
          }
        }, 80)
      }
    }

    rec.onerror = (ev) => {
      if (ev.error === 'no-speech' || ev.error === 'aborted') return
      if (ev.error === 'not-allowed') {
        setError('Micro refusé. Autorise dans les paramètres.')
        stopListening()
        return
      }
      if (ev.error === 'network') {
        setError('Connexion requise pour la dictée vocale.')
        stopListening()
      }
    }

    try { rec.start() } catch (e) {
      setError('Impossible de démarrer : ' + e.message)
    }
  }, [])

  // ── Démarrer l'écoute complète ──
  const startListening = useCallback(async () => {
    setError(null)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      startVolumeAnalyser(stream)
      listeningRef.current = true
      setIsListening(true)
      startRecognition()
    } catch (e) {
      if (e.name === 'NotAllowedError') setError('Micro refusé. Autorise dans les paramètres.')
      else setError('Micro inaccessible : ' + e.message)
    }
  }, [startVolumeAnalyser, startRecognition])

  // ── Arrêter ──
  const stopListening = useCallback(() => {
    listeningRef.current = false
    setIsListening(false)
    setInterim('')
    if (recognitionRef.current) {
      try {
        recognitionRef.current.onend = null
        recognitionRef.current.stop()
      } catch (e) {}
      recognitionRef.current = null
    }
    stopVolumeAnalyser()
  }, [stopVolumeAnalyser])

  // ── Toggle ──
  const toggleListening = useCallback(() => {
    if (isListening) stopListening()
    else startListening()
  }, [isListening, startListening, stopListening])

  // ── Reset transcription ──
  const resetTranscript = useCallback(() => {
    setTranscript('')
    setInterim('')
  }, [])

  // ── Nettoyage au démontage ──
  useEffect(() => {
    return () => {
      listeningRef.current = false
      stopListening()
    }
  }, [])

  return {
    isListening,
    transcript,
    interim,
    volume,
    error,
    toggleListening,
    stopListening,
    resetTranscript,
    setTranscript,
  }
}
