const { useState, useEffect, useCallback, useRef } = React;

        // Sidebar menu items based on lead states/filters
        const MENU_ITEMS = [
            { id: 'all', label: 'All Leads', icon: '📋', filter: null },
            { id: 'live-chats', label: 'Live Chats', icon: '💬', isLiveChats: true },
            { id: 'qualified', label: 'Qualified', icon: '✅', filter: 'Qualified' },
            { id: 'fresh', label: 'Fresh Leads', icon: '🆕', filter: 'Fresh' },
            { id: 'astro', label: 'Astro Sessions', icon: '🔮', filter: 'Astro Session' },
            { id: 'review', label: 'Manual Review', icon: '👁️', filter: 'Manual Review' },
            { id: 'closed', label: 'Closed', icon: '✔️', filter: 'Closed' },
            { id: 'disqualified', label: 'Disqualified', icon: '❌', filter: 'Disqualified', includeDQ: true },
        ];

        const TEAM_FILTERS = [
            { id: 'all-teams', label: 'All Teams' },
            { id: 'HQ', label: 'HQ - Premium' },
            { id: 'MQ', label: 'MQ - Mid Range' },
            { id: 'LQ', label: 'LQ - Standard' },
            { id: 'ASTRO', label: 'Astrologer' },
        ];

        const UTILITY_LINKS = [
            { href: '/leads-viewer', label: 'Leads Viewer', icon: '📊' },
            { href: '/logs', label: 'Logs', icon: '📝' },
            { href: '/image', label: 'Images', icon: '🖼️' },
        ];

        const StateBadge = ({ state, small }) => {
            const colors = {
                'Fresh': 'bg-blue-100 text-blue-700 border-blue-200',
                'Qualified': 'bg-green-100 text-green-700 border-green-200',
                'Astro Session': 'bg-purple-100 text-purple-700 border-purple-200',
                'Manual Review': 'bg-yellow-100 text-yellow-700 border-yellow-200',
                'Closed': 'bg-gray-700 text-white border-gray-800',
                'Disqualified': 'bg-red-100 text-red-700 border-red-200',
            };
            return (
                <span className={`px-2 py-0.5 rounded text-xs font-medium border ${colors[state] || 'bg-gray-100 text-gray-700 border-gray-200'} ${small ? 'text-[10px]' : ''}`}>
                    {state}
                </span>
            );
        };

        const formatMessageTime = (isoString) => {
            if (!isoString) return '';
            try {
                const d = new Date(isoString);
                const now = new Date();
                const isToday = d.toDateString() === now.toDateString();
                const yesterday = new Date(now);
                yesterday.setDate(yesterday.getDate() - 1);
                const isYesterday = d.toDateString() === yesterday.toDateString();

                const time = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
                if (isToday) return time;
                if (isYesterday) return `Yesterday ${time}`;
                return `${d.toLocaleDateString([], { day: 'numeric', month: 'short' })} ${time}`;
            } catch { return ''; }
        };

        // Chat View Component
        const ChatView = ({ leadId, lead, onClose }) => {
            const [messages, setMessages] = useState([]);
            const [loading, setLoading] = useState(true);
            const [isMuted, setIsMuted] = useState(false);
            const [newMessage, setNewMessage] = useState('');
            const [sending, setSending] = useState(false);
            const [currentStatus, setCurrentStatus] = useState(lead?.state || 'Fresh');
            const [statusUpdating, setStatusUpdating] = useState(false);
            const chatRef = useRef(null);

            const phone = (lead?.phone || '').replace(/[^0-9]/g, '');
            
            const LEAD_STATUSES = ['Fresh', 'Qualified', 'Astro Session', 'Manual Review', 'Proposal Pending', 'Open', 'Checkout Fresh', 'Closed', 'Disqualified'];

            const fetchChat = useCallback(async () => {
                try {
                    const res = await fetch(`/api/chat/by-lead/${leadId}`);
                    const data = await res.json();
                    setMessages(data.messages || []);
                    
                    // Check mute status
                    if (phone) {
                        const muteRes = await fetch(`/api/chat/mute-status/${phone}`);
                        const muteData = await muteRes.json();
                        setIsMuted(muteData.muted);
                    }
                } catch (e) { console.error(e); }
                setLoading(false);
            }, [leadId, phone]);

            useEffect(() => {
                fetchChat();
                const intervalId = setInterval(fetchChat, 30000);
                return () => clearInterval(intervalId);
            }, [fetchChat]);

            useEffect(() => {
                if (chatRef.current) chatRef.current.scrollTop = chatRef.current.scrollHeight;
            }, [messages]);

            const toggleMute = async () => {
                try {
                    const endpoint = isMuted ? 'unmute' : 'mute';
                    const res = await fetch(`/api/chat/${endpoint}/${phone}`, { method: 'POST' });
                    const data = await res.json();
                    setIsMuted(data.muted);
                } catch (e) { console.error(e); }
            };

            const updateStatus = async (newStatus) => {
                if (newStatus === currentStatus || statusUpdating) return;
                setStatusUpdating(true);
                try {
                    const res = await fetch('/api/lead/update-status', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ lead_id: leadId, status: newStatus })
                    });
                    const data = await res.json();
                    if (res.ok && data.success) {
                        setCurrentStatus(newStatus);
                    } else {
                        alert(data.error || 'Failed to update status');
                    }
                } catch (e) { 
                    console.error(e);
                    alert('Failed to update status');
                }
                setStatusUpdating(false);
            };

            const sendMessage = async () => {
                if (!newMessage.trim() || sending) return;
                setSending(true);
                try {
                    const res = await fetch('/api/chat/send', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ phone, message: newMessage })
                    });
                    if (res.ok) {
                        setMessages(prev => [...prev, { role: 'assistant', content: `[DASHBOARD] ${newMessage}`, is_customer: false }]);
                        setNewMessage('');
                    }
                } catch (e) { console.error(e); }
                setSending(false);
            };

            return (
                <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
                    <div className="bg-white rounded-lg shadow-2xl w-full max-w-3xl h-[85vh] flex flex-col">
                        {/* Header */}
                        <div className="flex items-center justify-between px-4 py-3 border-b bg-gray-50 rounded-t-lg">
                            <div className="flex items-center gap-3">
                                <div className="w-10 h-10 rounded-full bg-blue-500 flex items-center justify-center text-white font-semibold">
                                    {(lead?.name || 'U')[0].toUpperCase()}
                                </div>
                                <div>
                                    <div className="font-semibold text-gray-800">{lead?.name || 'Unknown'}</div>
                                    <div className="text-xs text-gray-500 font-mono">{lead?.phone}</div>
                                </div>
                            </div>
                            <div className="flex items-center gap-2">
                                {/* Status Dropdown */}
                                <select 
                                    value={currentStatus}
                                    onChange={(e) => updateStatus(e.target.value)}
                                    aria-label="Lead status"
                                    disabled={statusUpdating}
                                    className={`px-2 py-1.5 text-xs rounded font-medium border cursor-pointer ${statusUpdating ? 'opacity-50' : ''} ${
                                        currentStatus === 'Qualified' ? 'bg-green-100 text-green-700 border-green-200' :
                                        currentStatus === 'Disqualified' ? 'bg-red-100 text-red-700 border-red-200' :
                                        currentStatus === 'Astro Session' ? 'bg-purple-100 text-purple-700 border-purple-200' :
                                        currentStatus === 'Manual Review' ? 'bg-yellow-100 text-yellow-700 border-yellow-200' :
                                        currentStatus === 'Fresh' ? 'bg-blue-100 text-blue-700 border-blue-200' :
                                        currentStatus === 'Closed' ? 'bg-gray-700 text-white border-gray-800' :
                                        'bg-gray-100 text-gray-700 border-gray-200'
                                    }`}
                                >
                                    {LEAD_STATUSES.map(s => <option key={s} value={s}>{s}</option>)}
                                </select>
                                <button onClick={toggleMute}
                                    className={`px-3 py-1.5 text-xs rounded font-medium ${isMuted ? 'bg-red-500 hover:bg-red-600 text-white' : 'bg-yellow-500 hover:bg-yellow-600 text-white'}`}>
                                    {isMuted ? '🔇 Unmute Bot' : '🔊 Mute Bot'}
                                </button>
                                <a href={`https://wa.me/${phone}`} target="_blank"
                                   className="px-3 py-1.5 bg-green-500 hover:bg-green-600 text-white text-xs rounded font-medium">
                                    WhatsApp
                                </a>
                                <button onClick={onClose} aria-label="Close lead chat" className="p-1.5 hover:bg-gray-200 rounded text-gray-500">
                                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeWidth="2" d="M6 18L18 6M6 6l12 12"/></svg>
                                </button>
                            </div>
                        </div>

                        {/* Mute Warning */}
                        {isMuted && (
                            <div className="px-4 py-2 bg-red-100 border-b border-red-200 text-xs text-red-700 flex items-center gap-2">
                                <span>🔇</span> <span>Bot is MUTED for this chat. Messages will be logged but bot won't respond.</span>
                            </div>
                        )}

                        {/* Lead Info */}
                        <div className="px-4 py-2 bg-blue-50 border-b text-xs flex gap-4 flex-wrap">
                            <span className="font-mono text-blue-600 font-semibold">{lead?.lead_id}</span>
                            {lead?.gemstone && lead.gemstone !== '—' && <span>💎 {lead.gemstone}</span>}
                            {lead?.budget && lead.budget !== '—' && <span>💰 {lead.budget}</span>}
                            {lead?.team && lead.team !== '—' && <span>👤 {lead.team}</span>}
                            {lead?.country && lead.country !== '—' && <span>🌍 {lead.country}</span>}
                        </div>

                        {/* Messages */}
                        <div ref={chatRef} className="flex-1 overflow-y-auto p-4 bg-gray-50">
                            {loading ? (
                                <div className="flex justify-center py-10"><div className="animate-spin w-6 h-6 border-2 border-blue-500 border-t-transparent rounded-full"></div></div>
                            ) : messages.length === 0 ? (
                                <div className="text-center text-gray-400 py-10">No chat history found</div>
                            ) : (
                                <div className="space-y-3 max-w-2xl mx-auto">
                                    {messages.map((msg, i) => (
                                        <div key={i} className={`flex ${msg.is_customer ? 'justify-start' : 'justify-end'}`}>
                                            <div className={`max-w-[80%] px-3 py-2 ${msg.is_customer ? 'chat-bubble-customer' : 'chat-bubble-agent'}`}>
                                                <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                                                {msg.timestamp && (
                                                    <p className={`text-[10px] mt-1 ${msg.is_customer ? 'text-gray-400' : 'text-green-600/60'}`}>
                                                        {formatMessageTime(msg.timestamp)}
                                                    </p>
                                                )}
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>

                        {/* Send Message Input */}
                        <div className="px-4 py-3 border-t bg-gray-50 rounded-b-lg">
                            <div className="flex gap-2">
                                <input
                                    type="text"
                                    value={newMessage}
                                    onChange={(e) => setNewMessage(e.target.value)}
                                    onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
                                    aria-label="Message to send"
                                    placeholder="Type a message to send from dashboard..."
                                    className="flex-1 px-3 py-2 border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                                />
                                <button
                                    onClick={sendMessage}
                                    disabled={sending || !newMessage.trim()}
                                    className="px-4 py-2 bg-blue-500 hover:bg-blue-600 disabled:bg-gray-300 text-white text-sm rounded-lg font-medium">
                                    {sending ? '...' : 'Send'}
                                </button>
                            </div>
                            <p className="text-xs text-gray-400 mt-1">Messages sent here will be delivered via WhatsApp and marked as [DASHBOARD]</p>
                        </div>
                    </div>
                </div>
            );
        };

        // Live Chat View Component (for phone-based access without lead)
        const LiveChatView = ({ phone, onClose }) => {
            const [messages, setMessages] = useState([]);
            const [loading, setLoading] = useState(true);
            const [isMuted, setIsMuted] = useState(false);
            const [newMessage, setNewMessage] = useState('');
            const [sending, setSending] = useState(false);
            const chatRef = useRef(null);

            const phoneClean = (phone || '').replace(/[^0-9]/g, '');

            const fetchChat = useCallback(async () => {
                try {
                    const res = await fetch(`/api/chat/by-phone/${phoneClean}`);
                    const data = await res.json();
                    setMessages(data.messages || []);
                    setIsMuted(data.is_muted || false);
                } catch (e) { console.error(e); }
                setLoading(false);
            }, [phoneClean]);

            useEffect(() => {
                if (!phoneClean) return;
                fetchChat();
                const intervalId = setInterval(fetchChat, 30000);
                return () => clearInterval(intervalId);
            }, [phoneClean, fetchChat]);

            useEffect(() => {
                if (chatRef.current) chatRef.current.scrollTop = chatRef.current.scrollHeight;
            }, [messages]);

            const toggleMute = async () => {
                try {
                    const endpoint = isMuted ? 'unmute' : 'mute';
                    const res = await fetch(`/api/chat/${endpoint}/${phoneClean}`, { method: 'POST' });
                    const data = await res.json();
                    setIsMuted(data.muted);
                } catch (e) { console.error(e); }
            };

            const sendMessage = async () => {
                if (!newMessage.trim() || sending) return;
                setSending(true);
                try {
                    const res = await fetch('/api/chat/send', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ phone: phoneClean, message: newMessage })
                    });
                    if (res.ok) {
                        setMessages(prev => [...prev, { role: 'assistant', content: `[DASHBOARD] ${newMessage}`, is_customer: false }]);
                        setNewMessage('');
                    }
                } catch (e) { console.error(e); }
                setSending(false);
            };

            return (
                <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
                    <div className="bg-white rounded-lg shadow-2xl w-full max-w-3xl h-[85vh] flex flex-col">
                        {/* Header */}
                        <div className="flex items-center justify-between px-4 py-3 border-b bg-gray-50 rounded-t-lg">
                            <div className="flex items-center gap-3">
                                <div className="w-10 h-10 rounded-full bg-green-500 flex items-center justify-center text-white font-semibold">
                                    💬
                                </div>
                                <div>
                                    <div className="font-semibold text-gray-800">Live Chat</div>
                                    <div className="text-xs text-gray-500 font-mono">+{phoneClean}</div>
                                </div>
                            </div>
                            <div className="flex items-center gap-2">
                                <span className={`px-2 py-0.5 rounded text-xs font-medium ${isMuted ? 'bg-red-100 text-red-700' : 'bg-green-100 text-green-700'}`}>
                                    {isMuted ? '🔇 MUTED' : '🤖 BOT ACTIVE'}
                                </span>
                                <button onClick={toggleMute}
                                    className={`px-3 py-1.5 text-xs rounded font-medium ${isMuted ? 'bg-green-500 hover:bg-green-600 text-white' : 'bg-red-500 hover:bg-red-600 text-white'}`}>
                                    {isMuted ? '🔊 Unmute Bot' : '🔇 Mute Bot'}
                                </button>
                                <a href={`https://wa.me/${phoneClean}`} target="_blank"
                                   className="px-3 py-1.5 bg-green-500 hover:bg-green-600 text-white text-xs rounded font-medium">
                                    WhatsApp
                                </a>
                                <button onClick={onClose} aria-label="Close live chat" className="p-1.5 hover:bg-gray-200 rounded text-gray-500">
                                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeWidth="2" d="M6 18L18 6M6 6l12 12"/></svg>
                                </button>
                            </div>
                        </div>

                        {/* Mute Warning */}
                        {isMuted && (
                            <div className="px-4 py-2 bg-red-100 border-b border-red-200 text-xs text-red-700 flex items-center gap-2">
                                <span>🔇</span> <span>Bot is MUTED for this chat. You're in manual takeover mode.</span>
                            </div>
                        )}

                        {/* Messages */}
                        <div ref={chatRef} className="flex-1 overflow-y-auto p-4 bg-gray-50">
                            {loading ? (
                                <div className="flex justify-center py-10"><div className="animate-spin w-6 h-6 border-2 border-blue-500 border-t-transparent rounded-full"></div></div>
                            ) : messages.length === 0 ? (
                                <div className="text-center text-gray-400 py-10">No chat history found</div>
                            ) : (
                                <div className="space-y-3 max-w-2xl mx-auto">
                                    {messages.map((msg, i) => (
                                        <div key={i} className={`flex ${msg.is_customer ? 'justify-start' : 'justify-end'}`}>
                                            <div className={`max-w-[80%] px-3 py-2 ${msg.is_customer ? 'chat-bubble-customer' : 'chat-bubble-agent'}`}>
                                                <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                                                {msg.timestamp && (
                                                    <p className={`text-[10px] mt-1 ${msg.is_customer ? 'text-gray-400' : 'text-green-600/60'}`}>
                                                        {formatMessageTime(msg.timestamp)}
                                                    </p>
                                                )}
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>

                        {/* Send Message Input */}
                        <div className="px-4 py-3 border-t bg-gray-50 rounded-b-lg">
                            <div className="flex gap-2">
                                <input
                                    type="text"
                                    value={newMessage}
                                    onChange={(e) => setNewMessage(e.target.value)}
                                    onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
                                    aria-label="Message to send"
                                    placeholder="Type a message to send from dashboard..."
                                    className="flex-1 px-3 py-2 border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                                />
                                <button
                                    onClick={sendMessage}
                                    disabled={sending || !newMessage.trim()}
                                    className="px-4 py-2 bg-blue-500 hover:bg-blue-600 disabled:bg-gray-300 text-white text-sm rounded-lg font-medium">
                                    {sending ? '...' : 'Send'}
                                </button>
                            </div>
                            <p className="text-xs text-gray-400 mt-1">Messages sent here will be delivered via WhatsApp and marked as [DASHBOARD]</p>
                        </div>
                    </div>
                </div>
            );
        };

        // Live Chats Panel Component
        const LiveChatsPanel = () => {
            const [chats, setChats] = useState([]);
            const [loading, setLoading] = useState(true);
            const [search, setSearch] = useState('');
            const [sortOrder, setSortOrder] = useState('desc');
            const [page, setPage] = useState(1);
            const [totalPages, setTotalPages] = useState(1);
            const [total, setTotal] = useState(0);
            const [mutedCount, setMutedCount] = useState(0);
            const [mutedOnly, setMutedOnly] = useState(false);
            const [selectedPhone, setSelectedPhone] = useState(null);
            const [showChat, setShowChat] = useState(false);

            const fetchChats = useCallback(async () => {
                setLoading(true);
                try {
                    const params = new URLSearchParams({
                        page: page.toString(),
                        per_page: '20',
                        order: sortOrder,
                        muted_only: mutedOnly.toString(),
                    });
                    if (search) params.append('search', search);

                    const res = await fetch(`/api/live-chats?${params}`);
                    const data = await res.json();
                    setChats(data.chats || []);
                    setTotalPages(data.total_pages || 1);
                    setTotal(data.total || 0);
                    setMutedCount(data.muted_count || 0);
                } catch (e) { console.error(e); }
                setLoading(false);
            }, [page, sortOrder, search, mutedOnly]);

            useEffect(() => { fetchChats(); }, [fetchChats]);
            useEffect(() => {
                const intervalId = setInterval(fetchChats, 30000);
                return () => clearInterval(intervalId);
            }, [fetchChats]);
            useEffect(() => { setPage(1); }, [search, mutedOnly]);

            const handleMuteToggle = async (phone, currentlyMuted) => {
                try {
                    const endpoint = currentlyMuted ? 'unmute' : 'mute';
                    await fetch(`/api/chat/${endpoint}/${phone}`, { method: 'POST' });
                    fetchChats();
                } catch (e) { console.error(e); }
            };

            const formatTime = (isoString) => {
                if (!isoString) return '—';
                try {
                    const d = new Date(isoString);
                    const now = new Date();
                    const diffMs = now - d;
                    const diffMins = Math.floor(diffMs / 60000);
                    const diffHours = Math.floor(diffMs / 3600000);
                    const diffDays = Math.floor(diffMs / 86400000);
                    
                    if (diffMins < 1) return 'Just now';
                    if (diffMins < 60) return `${diffMins}m ago`;
                    if (diffHours < 24) return `${diffHours}h ago`;
                    if (diffDays < 7) return `${diffDays}d ago`;
                    return d.toLocaleDateString();
                } catch { return '—'; }
            };

            return (
                <div className="flex-1 flex flex-col overflow-hidden">
                    {/* Top Bar */}
                    <div className="bg-white border-b border-gray-200 px-4 py-3">
                        <div className="flex items-center justify-between gap-4">
                            <div className="flex items-center gap-3">
                                <span className="text-lg font-semibold text-gray-800">💬 Live Chats</span>
                                <span className="text-sm text-gray-400">({total})</span>
                                {mutedCount > 0 && (
                                    <span className="px-2 py-0.5 bg-red-100 text-red-700 text-xs rounded font-medium">
                                        🔇 {mutedCount} muted
                                    </span>
                                )}
                            </div>

                            <div className="flex items-center gap-3">
                                {/* Search */}
                                <div className="relative">
                                    <svg className="absolute left-2.5 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
                                    </svg>
                                    <input
                                        type="text"
                                        placeholder="Search phone or message..."
                                        value={search}
                                        onChange={e => setSearch(e.target.value)}
                                        aria-label="Search live chats"
                                        className="w-56 pl-8 pr-3 py-1.5 border border-gray-200 rounded text-sm"
                                    />
                                </div>

                                {/* Muted Only Toggle */}
                                <button 
                                    onClick={() => setMutedOnly(!mutedOnly)}
                                    className={`px-3 py-1.5 text-xs rounded font-medium border ${mutedOnly ? 'bg-red-500 text-white border-red-500' : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50'}`}>
                                    {mutedOnly ? '🔇 Muted Only' : 'Show All'}
                                </button>

                                {/* Sort */}
                                <select value={sortOrder} onChange={e => setSortOrder(e.target.value)}
                                    aria-label="Sort live chats"
                                    className="px-3 py-1.5 border border-gray-200 rounded text-sm bg-white">
                                    <option value="desc">Newest First</option>
                                    <option value="asc">Oldest First</option>
                                </select>

                                {/* Refresh */}
                                <button onClick={fetchChats}
                                    aria-label="Refresh live chats"
                                    className="p-1.5 border border-gray-200 rounded hover:bg-gray-50">
                                    <svg className="w-4 h-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeWidth="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/>
                                    </svg>
                                </button>
                            </div>
                        </div>
                    </div>

                    {/* Chat List */}
                    <div className="flex-1 overflow-auto">
                        <table className="w-full">
                            <thead className="bg-gray-50 sticky top-0">
                                <tr className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                    <th className="px-4 py-3 border-b">Phone</th>
                                    <th className="px-4 py-3 border-b">Name</th>
                                    <th className="px-4 py-3 border-b">Last Active</th>
                                    <th className="px-4 py-3 border-b">Messages</th>
                                    <th className="px-4 py-3 border-b">Last Customer Message</th>
                                    <th className="px-4 py-3 border-b">Status</th>
                                    <th className="px-4 py-3 border-b">Lead</th>
                                    <th className="px-4 py-3 border-b">Actions</th>
                                </tr>
                            </thead>
                            <tbody className="bg-white divide-y divide-gray-100">
                                {loading ? (
                                    [...Array(8)].map((_, i) => (
                                        <tr key={i}>{[...Array(8)].map((_, j) => (
                                            <td key={j} className="px-4 py-3"><div className="h-4 bg-gray-100 rounded animate-pulse"></div></td>
                                        ))}</tr>
                                    ))
                                ) : chats.length === 0 ? (
                                    <tr><td colSpan={8} className="px-4 py-12 text-center text-gray-400">No active chats found</td></tr>
                                ) : (
                                    chats.map((chat, idx) => (
                                        <tr key={chat.phone_clean + idx} 
                                            className={`table-row cursor-pointer transition ${chat.is_muted ? 'bg-red-50' : ''}`}
                                            onClick={() => { setSelectedPhone(chat.phone_clean); setShowChat(true); }}>
                                            <td className="px-4 py-2.5">
                                                <span className="font-mono text-xs text-gray-700">+{chat.phone_clean}</span>
                                            </td>
                                            <td className="px-4 py-2.5 text-xs text-gray-700 max-w-[120px] truncate">{chat.name || '—'}</td>
                                            <td className="px-4 py-2.5 text-xs text-gray-600">{formatTime(chat.last_message_time)}</td>
                                            <td className="px-4 py-2.5 text-xs text-gray-600">{chat.message_count}</td>
                                            <td className="px-4 py-2.5 text-xs text-gray-600 max-w-xs truncate">{chat.last_customer_msg || '—'}</td>
                                            <td className="px-4 py-2.5">
                                                <span className={`px-2 py-0.5 rounded text-xs font-medium ${chat.is_muted ? 'bg-red-100 text-red-700' : 'bg-green-100 text-green-700'}`}>
                                                    {chat.is_muted ? '🔇 Muted' : '🤖 Active'}
                                                </span>
                                            </td>
                                            <td className="px-4 py-2.5">
                                                {chat.has_lead ? (
                                                    <span className="px-2 py-0.5 bg-blue-100 text-blue-700 text-xs rounded">✓ Lead</span>
                                                ) : (
                                                    <span className="px-2 py-0.5 bg-gray-100 text-gray-500 text-xs rounded">No Lead</span>
                                                )}
                                            </td>
                                            <td className="px-4 py-2.5">
                                                <button 
                                                    onClick={(e) => { e.stopPropagation(); handleMuteToggle(chat.phone_clean, chat.is_muted); }}
                                                    className={`px-2 py-1 text-xs rounded font-medium ${chat.is_muted ? 'bg-green-500 hover:bg-green-600 text-white' : 'bg-red-500 hover:bg-red-600 text-white'}`}>
                                                    {chat.is_muted ? 'Unmute' : 'Mute'}
                                                </button>
                                            </td>
                                        </tr>
                                    ))
                                )}
                            </tbody>
                        </table>
                    </div>

                    {/* Pagination */}
                    <div className="bg-white border-t border-gray-200 px-4 py-2 flex items-center justify-between">
                        <span className="text-xs text-gray-500">{((page-1)*20)+1}-{Math.min(page*20, total)} of {total}</span>
                        <div className="flex items-center gap-1">
                            <button onClick={() => setPage(p => Math.max(1, p-1))} disabled={page <= 1}
                                aria-label="Previous live chats page"
                                className="px-2 py-1 border rounded text-xs hover:bg-gray-50 disabled:opacity-50">←</button>
                            <span className="px-3 py-1 border rounded text-xs bg-blue-50 text-blue-600 font-medium">{page}</span>
                            <button onClick={() => setPage(p => Math.min(totalPages, p+1))} disabled={page >= totalPages}
                                aria-label="Next live chats page"
                                className="px-2 py-1 border rounded text-xs hover:bg-gray-50 disabled:opacity-50">→</button>
                        </div>
                    </div>

                    {/* Chat Modal */}
                    {showChat && selectedPhone && (
                        <LiveChatView phone={selectedPhone} onClose={() => { setShowChat(false); setSelectedPhone(null); fetchChats(); }} />
                    )}
                </div>
            );
        };

        // Main App
        const App = () => {
            const [leads, setLeads] = useState([]);
            const [stats, setStats] = useState({});
            const [loading, setLoading] = useState(true);
            const [activeMenu, setActiveMenu] = useState('all');
            const [search, setSearch] = useState('');
            const [teamFilter, setTeamFilter] = useState('all-teams');
            const [sortOrder, setSortOrder] = useState('desc');
            const [page, setPage] = useState(1);
            const [totalPages, setTotalPages] = useState(1);
            const [total, setTotal] = useState(0);
            const [selectedLead, setSelectedLead] = useState(null);
            const [showChat, setShowChat] = useState(false);

            const currentMenuItem = MENU_ITEMS.find(m => m.id === activeMenu);

            const fetchLeads = useCallback(async () => {
                setLoading(true);
                try {
                    const params = new URLSearchParams({
                        page: page.toString(),
                        per_page: '15',
                        order: sortOrder,
                        include_disqualified: (currentMenuItem?.includeDQ || false).toString(),
                    });
                    if (currentMenuItem?.filter) params.append('state', currentMenuItem.filter);
                    if (search) params.append('search', search);
                    if (teamFilter !== 'all-teams') params.append('team', teamFilter);

                    const res = await fetch(`/api/leads?${params}`);
                    const data = await res.json();
                    setLeads(data.leads || []);
                    setTotalPages(data.total_pages || 1);
                    setTotal(data.total || 0);
                } catch (e) { console.error(e); }
                setLoading(false);
            }, [page, sortOrder, currentMenuItem, search, teamFilter]);

            const fetchStats = async () => {
                try {
                    const res = await fetch('/api/stats');
                    const data = await res.json();
                    // Also fetch live chats count
                    const liveRes = await fetch('/api/live-chats?per_page=1');
                    const liveData = await liveRes.json();
                    data.live_chats_count = liveData.total || 0;
                    data.muted_count = liveData.muted_count || 0;
                    setStats(data);
                } catch (e) { console.error(e); }
            };

            useEffect(() => { fetchLeads(); }, [fetchLeads]);
            useEffect(() => { fetchStats(); }, []);
            useEffect(() => {
                const intervalId = setInterval(() => {
                    window.location.reload();
                }, 420000);
                return () => clearInterval(intervalId);
            }, []);
            useEffect(() => { setPage(1); }, [activeMenu, search, teamFilter]);

            const handleRowClick = (lead) => {
                setSelectedLead(lead);
                setShowChat(true);
            };

            const getMenuCount = (menuId) => {
                if (menuId === 'all') return stats.total_qualified || 0;
                if (menuId === 'disqualified') return stats.total_disqualified || 0;
                if (menuId === 'live-chats') return stats.live_chats_count || 0;
                const item = MENU_ITEMS.find(m => m.id === menuId);
                return stats.by_state?.[item?.filter] || 0;
            };

            // Check if current menu is Live Chats
            const isLiveChatsView = activeMenu === 'live-chats';

            return (
                <div className="h-screen flex bg-gray-100">
                    {/* Sidebar */}
                    <div className="w-56 bg-white border-r border-gray-200 flex flex-col">
                        {/* Logo */}
                        <div className="p-4 border-b border-gray-100">
                            <div className="flex items-center">
                                <img
                                    src="/static/branding/gempundit-logo.png"
                                    alt="GemPundit logo"
                                    className="h-9 w-auto max-w-[10.5rem] object-contain"
                                />
                            </div>
                        </div>

                        {/* Menu */}
                        <div className="flex-1 overflow-y-auto sidebar py-2">
                            <div className="px-3 py-2 text-[10px] font-semibold text-gray-400 uppercase tracking-wider">Lead Spaces</div>
                            {MENU_ITEMS.map(item => (
                                <button
                                    key={item.id}
                                    onClick={() => setActiveMenu(item.id)}
                                    className={`w-full flex items-center justify-between px-3 py-2 text-sm hover:bg-gray-50 transition ${activeMenu === item.id ? 'bg-blue-50 text-blue-600 border-r-2 border-blue-500' : 'text-gray-600'}`}
                                >
                                    <span className="flex items-center gap-2">
                                        <span>{item.icon}</span>
                                        <span>{item.label}</span>
                                    </span>
                                    <span className={`text-xs px-1.5 py-0.5 rounded ${activeMenu === item.id ? 'bg-blue-100' : 'bg-gray-100'}`}>
                                        {getMenuCount(item.id)}
                                    </span>
                                </button>
                            ))}

                            <div className="px-3 py-2 mt-4 text-[10px] font-semibold text-gray-400 uppercase tracking-wider">Quick Stats</div>
                            <div className="px-3 py-2 text-sm text-gray-600">
                                <div className="flex justify-between py-1"><span>Today</span><span className="font-semibold text-blue-600">{stats.today_leads || 0}</span></div>
                                {stats.muted_count > 0 && (
                                    <div className="flex justify-between py-1"><span>🔇 Muted</span><span className="font-semibold text-red-600">{stats.muted_count}</span></div>
                                )}
                            </div>
                        </div>

                        <div className="border-t border-gray-100 p-3">
                            <div className="mb-2 text-[10px] font-semibold text-gray-400 uppercase tracking-wider">Tools</div>
                            <div className="space-y-1">
                                {UTILITY_LINKS.map(link => (
                                    <a
                                        key={link.href}
                                        href={link.href}
                                        className="flex items-center justify-between rounded-lg px-3 py-2 text-sm text-gray-600 transition hover:bg-gray-50 hover:text-gray-900"
                                    >
                                        <span className="flex items-center gap-2">
                                            <span>{link.icon}</span>
                                            <span>{link.label}</span>
                                        </span>
                                        <span className="text-gray-300">&gt;</span>
                                    </a>
                                ))}
                            </div>
                        </div>

                        {/* Footer */}
                        <div className="p-3 border-t border-gray-100 text-xs text-gray-400">
                            v1.0 - Lead Dashboard
                        </div>
                    </div>

                    {/* Main Content */}
                    {isLiveChatsView ? (
                        <LiveChatsPanel />
                    ) : (
                    <div className="flex-1 flex flex-col overflow-hidden">
                        {/* Top Bar */}
                        <div className="bg-white border-b border-gray-200 px-4 py-3">
                            <div className="flex items-center justify-between gap-4">
                                <div className="flex items-center gap-2">
                                    <span className="text-lg font-semibold text-gray-800">{currentMenuItem?.label || 'Leads'}</span>
                                    <span className="text-sm text-gray-400">({total})</span>
                                </div>

                                <div className="flex items-center gap-3">
                                    {/* Search */}
                                    <div className="relative">
                                        <svg className="absolute left-2.5 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
                                        </svg>
                                        <input
                                            type="text"
                                            placeholder="Filter by fields or search..."
                                            value={search}
                                            onChange={e => setSearch(e.target.value)}
                                            aria-label="Search leads"
                                            className="w-64 pl-8 pr-3 py-1.5 border border-gray-200 rounded text-sm"
                                        />
                                    </div>

                                    {/* Team Filter */}
                                    <select value={teamFilter} onChange={e => setTeamFilter(e.target.value)}
                                        aria-label="Filter leads by team"
                                        className="px-3 py-1.5 border border-gray-200 rounded text-sm bg-white">
                                        {TEAM_FILTERS.map(t => <option key={t.id} value={t.id}>{t.label}</option>)}
                                    </select>

                                    {/* Sort */}
                                    <select value={sortOrder} onChange={e => setSortOrder(e.target.value)}
                                        aria-label="Sort leads"
                                        className="px-3 py-1.5 border border-gray-200 rounded text-sm bg-white">
                                        <option value="desc">Newest First</option>
                                        <option value="asc">Oldest First</option>
                                    </select>

                                    {/* Refresh */}
                                    <button onClick={() => { fetchLeads(); fetchStats(); }}
                                        aria-label="Refresh leads"
                                        className="p-1.5 border border-gray-200 rounded hover:bg-gray-50">
                                        <svg className="w-4 h-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path strokeWidth="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/>
                                        </svg>
                                    </button>
                                </div>
                            </div>
                        </div>

                        {/* Table */}
                        <div className="flex-1 overflow-auto">
                            <table className="w-full">
                                <thead className="bg-gray-50 sticky top-0">
                                    <tr className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                        <th className="px-4 py-3 border-b">Lead ID</th>
                                        <th className="px-4 py-3 border-b">Created At</th>
                                        <th className="px-4 py-3 border-b">Phone</th>
                                        <th className="px-4 py-3 border-b">Name</th>
                                        <th className="px-4 py-3 border-b">Gemstone</th>
                                        <th className="px-4 py-3 border-b">Budget</th>
                                        <th className="px-4 py-3 border-b">State</th>
                                        <th className="px-4 py-3 border-b">Assigned To</th>
                                        <th className="px-4 py-3 border-b">Country</th>
                                    </tr>
                                </thead>
                                <tbody className="bg-white divide-y divide-gray-100">
                                    {loading ? (
                                        [...Array(8)].map((_, i) => (
                                            <tr key={i}>{[...Array(9)].map((_, j) => (
                                                <td key={j} className="px-4 py-3"><div className="h-4 bg-gray-100 rounded animate-pulse"></div></td>
                                            ))}</tr>
                                        ))
                                    ) : leads.length === 0 ? (
                                        <tr><td colSpan={9} className="px-4 py-12 text-center text-gray-400">No leads found</td></tr>
                                    ) : (
                                        leads.map((lead, idx) => (
                                            <tr key={lead.lead_id + idx} onClick={() => handleRowClick(lead)}
                                                className="table-row cursor-pointer transition">
                                                <td className="px-4 py-2.5">
                                                    <span className="text-blue-600 hover:underline font-medium text-xs">{lead.lead_id}</span>
                                                </td>
                                                <td className="px-4 py-2.5 text-xs text-gray-600">{lead.created_at?.split(',').slice(0,2).join(',')}</td>
                                                <td className="px-4 py-2.5">
                                                    <span className="font-mono text-xs text-gray-700">{lead.phone}</span>
                                                </td>
                                                <td className="px-4 py-2.5 text-sm text-gray-800">{lead.name}</td>
                                                <td className="px-4 py-2.5 text-xs text-gray-600">{lead.gemstone}</td>
                                                <td className="px-4 py-2.5 text-xs font-mono text-gray-600">{lead.budget}</td>
                                                <td className="px-4 py-2.5"><StateBadge state={lead.state} small /></td>
                                                <td className="px-4 py-2.5 text-xs text-gray-600">{lead.team}</td>
                                                <td className="px-4 py-2.5 text-xs text-gray-500">{lead.country}</td>
                                            </tr>
                                        ))
                                    )}
                                </tbody>
                            </table>
                        </div>

                        {/* Pagination */}
                        <div className="bg-white border-t border-gray-200 px-4 py-2 flex items-center justify-between">
                            <span className="text-xs text-gray-500">{((page-1)*15)+1}-{Math.min(page*15, total)} of {total}</span>
                            <div className="flex items-center gap-1">
                                <button onClick={() => setPage(p => Math.max(1, p-1))} disabled={page <= 1}
                                    aria-label="Previous leads page"
                                    className="px-2 py-1 border rounded text-xs hover:bg-gray-50 disabled:opacity-50">←</button>
                                <span className="px-3 py-1 border rounded text-xs bg-blue-50 text-blue-600 font-medium">{page}</span>
                                <button onClick={() => setPage(p => Math.min(totalPages, p+1))} disabled={page >= totalPages}
                                    aria-label="Next leads page"
                                    className="px-2 py-1 border rounded text-xs hover:bg-gray-50 disabled:opacity-50">→</button>
                            </div>
                        </div>
                    </div>
                    )}

                    {/* Chat Modal */}
                    {showChat && selectedLead && (
                        <ChatView leadId={selectedLead.lead_id} lead={selectedLead} onClose={() => { setShowChat(false); setSelectedLead(null); }} />
                    )}
                </div>
            );
        };

        ReactDOM.createRoot(document.getElementById('root')).render(<App />);
