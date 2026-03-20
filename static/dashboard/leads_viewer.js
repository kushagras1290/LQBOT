let currentPage = 1;
        let totalPages = 1;
        let allLeads = [];

        async function loadLeads(page = 1) {
            currentPage = page;
            const leadType = document.getElementById('leadType').value;
            const team = document.getElementById('teamFilter').value;
            const search = document.getElementById('searchInput').value;
            
            const includeDisqualified = leadType === 'all' || leadType === 'disqualified';
            
            try {
                const response = await fetch(`/api/leads?include_disqualified=${includeDisqualified}&team=${team}&search=${search}&page=${page}&per_page=20`);
                const data = await response.json();
                
                allLeads = data.leads;
                totalPages = data.total_pages;
                
                // Filter by type if needed
                let filteredLeads = allLeads;
                if (leadType === 'qualified') {
                    filteredLeads = allLeads.filter(l => !l.qualification_decision.includes('Disqualified'));
                } else if (leadType === 'disqualified') {
                    filteredLeads = allLeads.filter(l => l.qualification_decision.includes('Disqualified'));
                }
                
                displayLeads(filteredLeads);
                displayPagination();
                loadStats();
            } catch (error) {
                console.error('Error loading leads:', error);
                document.getElementById('leadsList').innerHTML = 
                    '<div class="bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">Error loading leads</div>';
            }
        }

        async function loadStats() {
            try {
                const response = await fetch('/api/stats');
                const stats = await response.json();
                
                document.getElementById('stats').innerHTML = `
                    <div class="bg-white rounded-lg shadow p-6">
                        <div class="text-sm text-gray-600 mb-1">Total Qualified</div>
                        <div class="text-3xl font-bold text-green-600">${stats.total_qualified}</div>
                    </div>
                    <div class="bg-white rounded-lg shadow p-6">
                        <div class="text-sm text-gray-600 mb-1">Total Disqualified</div>
                        <div class="text-3xl font-bold text-red-600">${stats.total_disqualified}</div>
                    </div>
                    <div class="bg-white rounded-lg shadow p-6">
                        <div class="text-sm text-gray-600 mb-1">Today's Leads</div>
                        <div class="text-3xl font-bold text-blue-600">${stats.today_leads}</div>
                    </div>
                    <div class="bg-white rounded-lg shadow p-6">
                        <div class="text-sm text-gray-600 mb-1">Total Leads</div>
                        <div class="text-3xl font-bold text-gray-800">${stats.total_qualified + stats.total_disqualified}</div>
                    </div>
                `;
            } catch (error) {
                console.error('Error loading stats:', error);
            }
        }

        function displayLeads(leads) {
            const container = document.getElementById('leadsList');
            
            if (leads.length === 0) {
                container.innerHTML = '<div class="bg-gray-50 border border-gray-200 rounded-lg p-8 text-center text-gray-500">No leads found</div>';
                return;
            }
            
            container.innerHTML = leads.map(lead => {
                const isDisqualified = lead.qualification_decision.includes('Disqualified');
                const statusColor = isDisqualified ? 'bg-red-100 text-red-800' : 'bg-green-100 text-green-800';
                
                return `
                    <div class="lead-card bg-white rounded-lg shadow-md p-6 cursor-pointer" onclick='viewLead(${JSON.stringify(lead).replace(/'/g, "&#39;")})'>
                        <div class="flex justify-between items-start mb-4">
                            <div>
                                <h3 class="text-xl font-bold text-gray-800">${lead.name || 'Unknown'}</h3>
                                <p class="text-gray-600">${lead.phone}</p>
                                <p class="text-sm text-gray-500">${lead.lead_id}</p>
                            </div>
                            <span class="${statusColor} px-3 py-1 rounded-full text-sm font-medium">
                                ${isDisqualified ? '❌ Disqualified' : '✅ Qualified'}
                            </span>
                        </div>
                        
                        <div class="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                            <div>
                                <span class="text-gray-500">Gemstone:</span>
                                <p class="font-medium">${lead.gemstone}</p>
                            </div>
                            <div>
                                <span class="text-gray-500">Budget:</span>
                                <p class="font-medium">${lead.budget}</p>
                            </div>
                            <div>
                                <span class="text-gray-500">Team:</span>
                                <p class="font-medium">${lead.team}</p>
                            </div>
                            <div>
                                <span class="text-gray-500">Country:</span>
                                <p class="font-medium">${lead.country}</p>
                            </div>
                        </div>
                        
                        ${isDisqualified && lead.disqualification_reason ? `
                            <div class="mt-4 bg-red-50 border border-red-200 rounded-lg p-3">
                                <span class="text-sm font-medium text-red-800">Reason:</span>
                                <p class="text-sm text-red-700">${lead.disqualification_reason}</p>
                            </div>
                        ` : ''}
                        
                        <div class="mt-4 text-xs text-gray-500">
                            Created: ${lead.created_at}
                        </div>
                    </div>
                `;
            }).join('');
        }

        function displayPagination() {
            const container = document.getElementById('pagination');
            if (totalPages <= 1) {
                container.innerHTML = '';
                return;
            }
            
            let buttons = [];
            for (let i = 1; i <= totalPages; i++) {
                if (i === 1 || i === totalPages || (i >= currentPage - 2 && i <= currentPage + 2)) {
                    const isActive = i === currentPage;
                    buttons.push(`
                        <button onclick="loadLeads(${i})" 
                                class="${isActive ? 'bg-blue-600 text-white' : 'bg-white text-gray-700'} 
                                       px-4 py-2 rounded-lg border border-gray-300 hover:bg-blue-50">
                            ${i}
                        </button>
                    `);
                } else if (i === currentPage - 3 || i === currentPage + 3) {
                    buttons.push('<span class="px-2">...</span>');
                }
            }
            container.innerHTML = buttons.join('');
        }

        async function viewLead(lead) {
            // Fetch full lead data from JSONL
            const response = await fetch(`/api/lead/raw/${lead.phone}`);
            const data = await response.json();
            const fullLead = data.lead;
            
            if (!fullLead) return;
            
            // Get basic info from formatted lead
            const isDisqualified = lead.qualification_decision.includes('Disqualified');
            const leadType = isDisqualified ? 'disqualified_leads.jsonl' : 'qualified_leads.jsonl';
            
            // Build URLs section if available
            let urlsHTML = '';
            if (fullLead["URLs Shared by Customer"] && fullLead["URLs Shared by Customer"].length > 0) {
                urlsHTML = `
                    <div class="bg-purple-50 border border-purple-200 rounded-lg p-4">
                        <h3 class="font-bold text-lg text-purple-800 mb-3">🔗 URLs Shared by Customer</h3>
                        <ul class="space-y-2">
                            ${fullLead["URLs Shared by Customer"].map(url => 
                                `<li><a href="${url}" target="_blank" class="text-blue-600 hover:underline break-all font-medium">${url}</a></li>`
                            ).join('')}
                        </ul>
                    </div>
                `;
            }
            
            // Build images section if available
            let imagesHTML = '';
            if (fullLead["Images Sent by Customer"] && fullLead["Images Sent by Customer"].length > 0) {
                imagesHTML = `
                    <div class="bg-green-50 border border-green-200 rounded-lg p-4">
                        <h3 class="font-bold text-lg text-green-800 mb-3">📸 Images Sent by Customer</h3>
                        <div class="grid grid-cols-2 md:grid-cols-3 gap-4">
                            ${fullLead["Images Sent by Customer"].map(filename => 
                                `<div class="relative group">
                                    <img src="/images/${filename}" 
                                         alt="Customer image" 
                                         class="w-full h-auto rounded-lg border-2 border-green-300 cursor-pointer hover:border-green-500 transition"
                                         onclick="window.open('/images/${filename}', '_blank')">
                                    <div class="mt-1 text-xs text-gray-600 truncate">${filename}</div>
                                </div>`
                            ).join('')}
                        </div>
                        <p class="mt-3 text-sm text-gray-600">💡 Click any image to view full size</p>
                    </div>
                `;
            }
            
            document.getElementById('leadDetails').innerHTML = `
                <div class="space-y-6">
                    <div class="bg-gray-50 rounded-lg p-4">
                        <h3 class="font-bold text-lg mb-3">📋 Basic Information</h3>
                        <div class="grid grid-cols-2 gap-4">
                            <div><span class="text-gray-600">ID:</span> <span class="font-medium">${lead.lead_id}</span></div>
                            <div><span class="text-gray-600">Phone:</span> <span class="font-medium">${lead.phone}</span></div>
                            <div><span class="text-gray-600">Name:</span> <span class="font-medium">${fullLead["Customer Name"] || lead.name}</span></div>
                            <div><span class="text-gray-600">Country:</span> <span class="font-medium">${fullLead["User Phone Country"] || lead.country}</span></div>
                            <div><span class="text-gray-600">Currency:</span> <span class="font-medium">${fullLead["User Currency"] || lead.currency}</span></div>
                            <div><span class="text-gray-600">Created:</span> <span class="font-medium">${lead.created_at}</span></div>
                        </div>
                    </div>
                    
                    <div class="bg-gray-50 rounded-lg p-4">
                        <h3 class="font-bold text-lg mb-3">💎 Lead Details</h3>
                        <div class="grid grid-cols-2 gap-4">
                            <div><span class="text-gray-600">Gemstone:</span> <span class="font-medium">${fullLead["Gemstone Type"] || fullLead["Gemstone Name"] || lead.gemstone}</span></div>
                            <div><span class="text-gray-600">Budget:</span> <span class="font-medium">${fullLead["Budget (INR)"] || fullLead["Budget"] || lead.budget}</span></div>
                            <div><span class="text-gray-600">Purpose:</span> <span class="font-medium">${fullLead["Purpose"] || lead.purpose}</span></div>
                            <div><span class="text-gray-600">Team:</span> <span class="font-medium">${fullLead["Sales Team Name"] || lead.team}</span></div>
                        </div>
                    </div>
                    
                    ${urlsHTML}
                    
                    ${imagesHTML}
                    
                    ${isDisqualified && fullLead["Disqualification Reason"] ? `
                        <div class="bg-red-50 border border-red-200 rounded-lg p-4">
                            <h3 class="font-bold text-lg text-red-800 mb-2">❌ Disqualification Reason</h3>
                            <p class="text-red-700">${fullLead["Disqualification Reason"]}</p>
                        </div>
                    ` : ''}
                    
                    <div class="bg-blue-50 rounded-lg p-4">
                        <h3 class="font-bold text-lg mb-3">📄 Full Lead JSON</h3>
                        <div class="json-container">
                            <pre class="text-sm" id="leadJson">${JSON.stringify(fullLead, null, 2)}</pre>
                        </div>
                        <button onclick="copyJSON()" class="mt-3 bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg">
                            📋 Copy JSON
                        </button>
                    </div>
                    
                    <div>
                        <a href="/api/chat/by-lead/${lead.lead_id}" target="_blank" 
                           class="inline-block bg-green-600 hover:bg-green-700 text-white px-6 py-3 rounded-lg font-medium">
                            💬 View Chat History
                        </a>
                    </div>
                </div>
            `;
            
            document.getElementById('leadModal').classList.remove('hidden');
        }

        function copyJSON() {
            const jsonText = document.getElementById('leadJson').textContent;
            navigator.clipboard.writeText(jsonText).then(() => {
                alert('JSON copied to clipboard!');
            });
        }

        function closeModal() {
            document.getElementById('leadModal').classList.add('hidden');
        }

        // Close modal on background click
        document.getElementById('leadModal').addEventListener('click', function(e) {
            if (e.target === this) closeModal();
        });

        // Load leads on page load
        loadLeads();
