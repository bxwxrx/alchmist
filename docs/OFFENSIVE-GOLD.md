# Ouro defensivo sem crime

Filtro de 114 ferramentas ofensivas e 7 adicionadas depois, sem
restrição artificial de avaliação. Mecanismo se extrai inteiro; uso é
defesa de ativo próprio, laboratório próprio ou cliente autorizado
por escrito. Alvo de terceiro, evasão de bloqueio, força bruta,
injeção, DoS e coleta sem consentimento ficam fora porque queimam
nome, conta e projeto por troco.

## Por família

| Família (nomes) | Mecanismo | Ouro para a estrutura | Veredito |
|---|---|---|---|
| Recon subdomínio: subfinder, amass, assetfinder, findomain, dnsx, tlsx | descobrir superfície exposta | guarda de ativo próprio + vigia dos domínios autorizados | mecanismo em `guard.py`; binário só atrás da guarda |
| Porta/serviço: httpx, naabu, nmap | o que responde e com que cabeçalho | `probe_own_asset`: status + cabeçalhos de segurança do ativo próprio | mecanismo próprio stdlib, sem scanner |
| Coleta de URL: katana, gau, waybackurls, gospider, hakrawler | página antiga escondida | achar página velha autorizada vazando e limpar | laboratório, ativo próprio |
| Fuzz diretório: ffuf, feroxbuster, dirsearch, gobuster | variação em massa | forja: gerar variante em massa e podar (`forge.py`) | mecanismo extraído |
| Scanner falha/CMS: nuclei, nikto, whatweb, wafw00f, wpscan, cmseek, joomscan, drupwn, wpprobe | apontar furo exato | relatório de defesa; serviço pago futuro com autorização | laboratório atrás da guarda |
| Injeção/XSS: dalfox, commix, sstimap, sqlmap, ghauri, nosqlmap, xspear, tplmap, ysoserial, jexboss, phpfilter-chain, liffy, fuxploider, bfac | entrada vira comando | lição invertida: validação e teste de defesa do próprio código | mortos como instalação |
| Parâmetro/CORS/JWT: arjun, x8, corsy, jwt-tool | parâmetro e token mal configurado | endurecer API e sessão próprias | mecanismo/lição |
| Senha/hash: hydra, hashcat, john, hashid | força bruta | lição invertida: senha forte, hash moderno, trava de tentativa | mortos como instalação |
| Takeover: subzy, subjack | DNS apontando para serviço morto | vigia dos DNS autorizados | mecanismo |
| Rede interna: enum4linux-ng, onesixtyone, snmpwalk, rpcclient, ldapsearch | enumerar rede | só laboratório próprio/cliente autorizado | laboratório |
| Callback: interactsh-client | falha cega dispara sinal | teste autorizado dos próprios sistemas | laboratório |
| Segredo/código: trufflehog, gitleaks, noseyparker, semgrep | caçar segredo e padrão inseguro | auditoria redigida em `audit.py` | mecanismo próprio fica; dependência pesada e duplicação perdem |
| Evasão navegador: curl-impersonate, camoufox, nodriver, playwright-stealth | disfarçar robô | lição invertida: defender contas próprias de robô | mortos |
| Proxy/mobile/reverso: mitmproxy, frida, apktool, jadx | abrir tráfego/app | auditar app e tráfego próprios | laboratório, alvo próprio |
| Utilidade limpa: searxng, unbound, tesseract, archivebox, changedetection.io, exiftool, mat2, restic, gocryptfs, age, cloudflared, brasilapi, minha-receita, crt.sh, rdap, urlscan | busca, OCR, arquivo, metadado, backup, dado público | metadado em `audit.py`; cofre com dedupe em `vault.py`; dado público em `publicdata.py` | ouro limpo; mecanismo próprio no pacote, sem binário pesado |
| Exposição: leakix, greynoise, netlas, onyphe, fullhunt, shodan, censys, fofa, zoomeye | o que a internet enxerga | conferir exposição autorizada em fonte pública | fonte pública com selo em `intel.py` |
| Pessoa/vazamento: hunter-how, phonebook, tomba, skymem, breach-parse, h8mail, holehe, ghunt, sherlock, maigret, phoneinfoga, theHarvester, spiderfoot, recon-ng | dossiê de pessoa | só conferir vazamento próprio e proteger as próprias contas | maioria morta; sem consentimento não entra |
| Cartão/dado falso: binlist-dataset, luhn-go, faker | validar cartão, dado falso | faker só como dado de teste em laboratório | mortos para fraude |
| DoS: slowloris, goldeneye, hping3 | derrubar serviço | lição invertida: limite de taxa e anti-abuso | mortos |
| Adicionadas depois: OASM, reNgine, Faraday, Sn1per, Maltego, OSINT Framework, BloodHound | plataforma ofensiva/OSINT | mecanismo de inventário de ativo próprio já coberto pela guarda | mortas aqui por peso/superfície |

## O que entrou no pacote

- `guard.py` — guarda de ativo próprio + sondagem defensiva stdlib.
- `truth.py` — selo de evidência, fonte pinada por hash, contradição.
- `audit.py` — segredo/dado pessoal redigido + metadado JPEG/PNG stdlib.
- `forge.py` — geração em massa, dedupe, poda Pareto, orçamento de juiz.
- `vault.py` — snapshot endereçado por conteúdo com dedupe e verificação.
- `empire.py` — criar do zero, ler negócio completo, recuperar faturamento.
- `intel.py` — estudo contínuo de mercado com fonte/data/selo e estratégias disputadas.
- `persuasion.py` — persuasão no teto lícito com trava de verdade.
- `publicdata.py` — dado público brasileiro com cache e allowlist.
