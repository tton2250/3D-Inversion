import { Terminal, X } from 'lucide-react'
import { useAppStore } from '../store/appStore'
import { useEffect, useRef } from 'react'

export default function ConsoleOutput() {
  const { logs, clearLogs } = useAppStore()
  const consoleRef = useRef(null)
  
  useEffect(() => {
    if (consoleRef.current) {
      consoleRef.current.scrollTop = consoleRef.current.scrollHeight
    }
  }, [logs])
  
  return (
    <div className="flex flex-col h-full">
      <div className="p-2 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Terminal className="w-4 h-4 text-slate-400" />
          <h2 className="text-xs font-semibold text-slate-300">Console Output</h2>
        </div>
        <button
          onClick={clearLogs}
          className="p-1 hover:bg-slate-800 rounded transition-colors"
          title="Clear console"
        >
          <X className="w-4 h-4 text-slate-400" />
        </button>
      </div>
      
      <div ref={consoleRef} className="flex-1 overflow-y-auto p-2 font-mono text-xs">
        {logs.length === 0 ? (
          <div className="text-slate-600 italic">No messages</div>
        ) : (
          logs.map((log) => (
            <div key={log.id} className="flex gap-2 py-1">
              <span className="text-slate-500">{log.timestamp}</span>
              <span className={getLogColor(log.type)}>{getLogIcon(log.type)}</span>
              <span className="text-slate-300">{log.message}</span>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

function getLogColor(type) {
  switch (type) {
    case 'success': return 'text-green-500'
    case 'error': return 'text-red-500'
    case 'warning': return 'text-yellow-500'
    default: return 'text-blue-500'
  }
}

function getLogIcon(type) {
  switch (type) {
    case 'success': return '✓'
    case 'error': return '✗'
    case 'warning': return '⚠'
    default: return 'ℹ'
  }
}
