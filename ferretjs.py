import os
import re
import json
import argparse
import requests
import time
import threading
import logging
import subprocess
import multiprocessing
import statistics
from collections import defaultdict, Counter
from tqdm import tqdm
from urllib.parse import urljoin, urlparse, quote
from colorama import init, Fore, Style, Back
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# Rich library imports for interactive dashboard
try:
    from rich.console import Console
    from rich.table import Table
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeRemainingColumn
    from rich.layout import Layout
    from rich.panel import Panel
    from rich.live import Live
    from rich.columns import Columns
    from rich.text import Text
    from rich.align import Align
    from rich.rule import Rule
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    print("[!] Rich library not available. Install with: pip install rich")

# Initialize colorama for colored terminal output
init(autoreset=True)

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}

# Comprehensive list of user agents for random selection
USER_AGENTS = [
    # Chrome Windows
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
    
    # Chrome macOS
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    
    # Chrome Linux
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    
    # Firefox Windows
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:119.0) Gecko/20100101 Firefox/119.0',
    
    # Firefox macOS
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:120.0) Gecko/20100101 Firefox/120.0',
    
    # Firefox Linux
    'Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0',
    
    # Safari macOS
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Safari/605.1.15',
    
    # Edge Windows
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0',
    
    # Edge macOS
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0',
    
    # Mobile Chrome Android
    'Mozilla/5.0 (Linux; Android 13; SM-G998B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36',
    'Mozilla/5.0 (Linux; Android 12; SM-G975F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Mobile Safari/537.36',
    
    # Mobile Safari iOS
    'Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
    'Mozilla/5.0 (iPad; CPU OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
    
    # Opera
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 OPR/106.0.0.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 OPR/106.0.0.0',
    
    # Vivaldi
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Vivaldi/6.5.3206.48',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Vivaldi/6.5.3206.48',
    
    # Brave
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Brave/120.0.0.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Brave/120.0.0.0'
]

# Global variables
random_agent_enabled = False
global_progress = None
console = Console() if RICH_AVAILABLE else None
debug_mode = False

# Dashboard state
class DashboardState:
    def __init__(self):
        self.total_urls = 0
        self.processed_urls = 0
        self.findings = []
        self.current_task = "Initializing..."
        self.start_time = time.time()
        self.errors = []
        self.categories = {}
        
    def add_finding(self, category, value, location):
        self.findings.append((category, value, location))
        self.categories[category] = self.categories.get(category, 0) + 1
        
    def add_error(self, error):
        self.errors.append(error)
        
    def get_stats(self):
        return {
            'total_urls': self.total_urls,
            'processed_urls': self.processed_urls,
            'findings_count': len(self.findings),
            'categories_count': len(self.categories),
            'errors_count': len(self.errors),
            'elapsed_time': time.time() - self.start_time
        }

dashboard_state = DashboardState()

# Vulnerability trends and analytics
class VulnerabilityAnalytics:
    def __init__(self):
        self.vulnerability_data = []
        self.file_vulnerability_counts = defaultdict(int)
        self.category_counts = defaultdict(int)
        self.severity_counts = defaultdict(int)
        self.framework_vulnerability_counts = defaultdict(int)
        self.hotspots = []
        self.vulnerability_density = {}
        self.trend_analysis = {}
        
    def add_vulnerability(self, vulnerability, file_path):
        """Add vulnerability data for analysis"""
        self.vulnerability_data.append({
            'file_path': file_path,
            'vulnerability': vulnerability,
            'timestamp': time.time()
        })
        
        # Update counts
        self.file_vulnerability_counts[file_path] += 1
        self.category_counts[vulnerability.get('category', 'unknown')] += 1
        self.severity_counts[vulnerability.get('severity', 'unknown')] += 1
        
        # Framework-specific tracking
        context = vulnerability.get('context_analysis', {})
        framework = context.get('framework_context', 'vanilla')
        if framework != 'vanilla':
            self.framework_vulnerability_counts[framework] += 1
    
    def calculate_vulnerability_density(self):
        """Calculate vulnerability density per file and directory"""
        file_sizes = {}
        directory_vulns = defaultdict(int)
        directory_files = defaultdict(int)
        
        for vuln_data in self.vulnerability_data:
            file_path = vuln_data['file_path']
            directory = os.path.dirname(file_path)
            
            # Get file size if not cached
            if file_path not in file_sizes:
                try:
                    file_sizes[file_path] = os.path.getsize(file_path)
                except:
                    file_sizes[file_path] = 1000  # Default size
            
            directory_vulns[directory] += 1
            directory_files[directory] = len(set(
                vuln['file_path'] for vuln in self.vulnerability_data 
                if os.path.dirname(vuln['file_path']) == directory
            ))
        
        # Calculate density (vulnerabilities per KB)
        for file_path, vuln_count in self.file_vulnerability_counts.items():
            size_kb = file_sizes.get(file_path, 1000) / 1024
            self.vulnerability_density[file_path] = vuln_count / max(size_kb, 0.1)
        
        return directory_vulns, directory_files
    
    def identify_hotspots(self, threshold=3):
        """Identify hotspot files with multiple vulnerabilities"""
        hotspots = []
        
        for file_path, vuln_count in self.file_vulnerability_counts.items():
            if vuln_count >= threshold:
                # Get vulnerability details for this file
                file_vulns = [v for v in self.vulnerability_data if v['file_path'] == file_path]
                
                # Calculate risk metrics
                risk_scores = [v['vulnerability'].get('risk_score', 0) for v in file_vulns]
                avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0
                max_risk = max(risk_scores) if risk_scores else 0
                
                # Get severity distribution
                severities = [v['vulnerability'].get('severity', 'unknown') for v in file_vulns]
                severity_dist = Counter(severities)
                
                # Get category distribution
                categories = [v['vulnerability'].get('category', 'unknown') for v in file_vulns]
                category_dist = Counter(categories)
                
                hotspot = {
                    'file_path': file_path,
                    'vulnerability_count': vuln_count,
                    'average_risk_score': round(avg_risk, 2),
                    'max_risk_score': round(max_risk, 2),
                    'density': self.vulnerability_density.get(file_path, 0),
                    'severity_distribution': dict(severity_dist),
                    'category_distribution': dict(category_dist),
                    'vulnerabilities': file_vulns
                }
                hotspots.append(hotspot)
        
        # Sort by vulnerability count and risk score
        hotspots.sort(key=lambda x: (x['vulnerability_count'], x['max_risk_score']), reverse=True)
        self.hotspots = hotspots
        return hotspots
    
    def generate_vulnerability_trends(self):
        """Generate vulnerability trend analysis"""
        if not self.vulnerability_data:
            return {}
        
        # Time-based analysis (if multiple scans)
        timestamps = [v['timestamp'] for v in self.vulnerability_data]
        time_span = max(timestamps) - min(timestamps)
        
        # Category trends
        category_trends = {}
        for category, count in self.category_counts.items():
            category_trends[category] = {
                'count': count,
                'percentage': round((count / len(self.vulnerability_data)) * 100, 2),
                'severity_breakdown': {}
            }
        
        # Severity trends
        severity_trends = {}
        for severity, count in self.severity_counts.items():
            severity_trends[severity] = {
                'count': count,
                'percentage': round((count / len(self.vulnerability_data)) * 100, 2)
            }
        
        # Framework vulnerability correlation
        framework_analysis = {}
        for framework, count in self.framework_vulnerability_counts.items():
            framework_analysis[framework] = {
                'vulnerability_count': count,
                'files_affected': len(set(
                    v['file_path'] for v in self.vulnerability_data 
                    if v['vulnerability'].get('context_analysis', {}).get('framework_context', '') == framework
                ))
            }
        
        self.trend_analysis = {
            'total_vulnerabilities': len(self.vulnerability_data),
            'unique_files_affected': len(self.file_vulnerability_counts),
            'category_trends': category_trends,
            'severity_trends': severity_trends,
            'framework_analysis': framework_analysis,
            'top_categories': sorted(self.category_counts.items(), key=lambda x: x[1], reverse=True)[:5],
            'scan_duration': time_span
        }
        
        return self.trend_analysis
    
    def get_recommendations(self):
        """Generate fix prioritization recommendations"""
        recommendations = []
        
        # High-priority files (hotspots)
        if self.hotspots:
            recommendations.append({
                'type': 'hotspot',
                'priority': 'high',
                'message': f"Focus on {len(self.hotspots)} hotspot files with multiple vulnerabilities",
                'files': [h['file_path'] for h in self.hotspots[:5]]
            })
        
        # Critical vulnerabilities
        critical_vulns = [v for v in self.vulnerability_data if v['vulnerability'].get('severity') == 'critical']
        if critical_vulns:
            recommendations.append({
                'type': 'critical',
                'priority': 'critical',
                'message': f"Address {len(critical_vulns)} critical vulnerabilities immediately",
                'files': list(set(v['file_path'] for v in critical_vulns))
            })
        
        # Framework-specific recommendations
        for framework, data in self.framework_vulnerability_counts.items():
            if data > 5:  # Framework with many vulnerabilities
                recommendations.append({
                    'type': 'framework',
                    'priority': 'medium',
                    'message': f"Review {framework} security patterns - {data} vulnerabilities found",
                    'framework': framework
                })
        
        return recommendations

vulnerability_analytics = VulnerabilityAnalytics()

def display_vulnerability_analytics():
    """Display comprehensive vulnerability analytics and trends"""
    if not vulnerability_analytics.vulnerability_data:
        return
    
    print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}🔍 VULNERABILITY ANALYTICS & TRENDS{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    
    # Limit processing for large datasets to prevent performance issues
    total_vulns = len(vulnerability_analytics.vulnerability_data)
    if total_vulns > 1000:
        print(f"{Fore.YELLOW}Large dataset detected ({total_vulns} vulnerabilities). Showing summary only...{Style.RESET_ALL}")
        # Show basic stats without heavy processing
        basic_stats = {
            'total_vulnerabilities': total_vulns,
            'unique_files_affected': len(vulnerability_analytics.file_vulnerability_counts),
            'scan_duration': 0.0
        }
        print(f"\n{Fore.GREEN}📊 BASIC VULNERABILITY STATS{Style.RESET_ALL}")
        print(f"   Total Vulnerabilities: {basic_stats['total_vulnerabilities']}")
        print(f"   Files Affected: {basic_stats['unique_files_affected']}")
        
        # Show top categories only
        print(f"\n{Fore.MAGENTA}📈 TOP VULNERABILITY CATEGORIES{Style.RESET_ALL}")
        top_categories = sorted(vulnerability_analytics.category_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        for category, count in top_categories:
            percentage = round((count / total_vulns) * 100, 1)
            print(f"   {category}: {count} ({percentage}%)")
        
        print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        return
    
    # Generate analytics for smaller datasets
    vulnerability_analytics.calculate_vulnerability_density()
    hotspots = vulnerability_analytics.identify_hotspots()
    trends = vulnerability_analytics.generate_vulnerability_trends()
    recommendations = vulnerability_analytics.get_recommendations()
    
    # Display trends
    print(f"\n{Fore.GREEN}📊 VULNERABILITY TRENDS{Style.RESET_ALL}")
    print(f"   Total Vulnerabilities: {trends['total_vulnerabilities']}")
    print(f"   Files Affected: {trends['unique_files_affected']}")
    print(f"   Scan Duration: {trends['scan_duration']:.2f}s")
    
    # Display severity distribution
    print(f"\n{Fore.BLUE}⚠️  SEVERITY DISTRIBUTION{Style.RESET_ALL}")
    for severity, data in sorted(trends['severity_trends'].items(), 
                               key=lambda x: {'critical': 4, 'high': 3, 'medium': 2, 'low': 1}.get(x[0], 0), 
                               reverse=True):
        color = {'critical': Fore.RED, 'high': Fore.RED, 'medium': Fore.YELLOW, 'low': Fore.GREEN}.get(severity, Fore.WHITE)
        print(f"   {color}{severity.upper()}: {data['count']} ({data['percentage']}%){Style.RESET_ALL}")
    
    # Display top categories
    print(f"\n{Fore.MAGENTA}📈 TOP VULNERABILITY CATEGORIES{Style.RESET_ALL}")
    for category, count in trends['top_categories']:
        percentage = round((count / trends['total_vulnerabilities']) * 100, 1)
        print(f"   {category}: {count} ({percentage}%)")
    
    # Display framework analysis
    if trends['framework_analysis']:
        print(f"\n{Fore.CYAN}🔧 FRAMEWORK ANALYSIS{Style.RESET_ALL}")
        for framework, data in sorted(trends['framework_analysis'].items(), 
                                    key=lambda x: x[1]['vulnerability_count'], reverse=True):
            print(f"   {framework}: {data['vulnerability_count']} vulnerabilities in {data['files_affected']} files")
    
    # Display hotspots
    if hotspots:
        print(f"\n{Fore.RED}🔥 VULNERABILITY HOTSPOTS{Style.RESET_ALL}")
        print(f"   Found {len(hotspots)} files with multiple vulnerabilities")
        for i, hotspot in enumerate(hotspots[:5], 1):
            print(f"   {i}. {hotspot['file_path']}")
            print(f"      Vulnerabilities: {hotspot['vulnerability_count']}")
            print(f"      Max Risk Score: {hotspot['max_risk_score']}")
            print(f"      Avg Risk Score: {hotspot['average_risk_score']}")
            print(f"      Density: {hotspot['density']:.2f} vulns/KB")
            
            # Show top severities
            severities = sorted(hotspot['severity_distribution'].items(), 
                             key=lambda x: {'critical': 4, 'high': 3, 'medium': 2, 'low': 1}.get(x[0], 0), 
                             reverse=True)
            sev_str = ", ".join([f"{sev}: {count}" for sev, count in severities if count > 0])
            print(f"      Severities: {sev_str}")
    
    # Display recommendations
    if recommendations:
        print(f"\n{Fore.YELLOW}💡 RECOMMENDATIONS{Style.RESET_ALL}")
        for rec in recommendations:
            priority_color = {'critical': Fore.RED, 'high': Fore.RED, 'medium': Fore.YELLOW, 'low': Fore.GREEN}.get(rec['priority'], Fore.WHITE)
            print(f"   {priority_color}[{rec['priority'].upper()}] {rec['message']}{Style.RESET_ALL}")
            
            if rec['type'] == 'hotspot' and 'files' in rec:
                print(f"      Files: {', '.join(rec['files'][:3])}")
                if len(rec['files']) > 3:
                    print(f"      ... and {len(rec['files']) - 3} more")
            elif rec['type'] == 'critical' and 'files' in rec:
                print(f"      Critical files: {len(rec['files'])}")
            elif rec['type'] == 'framework' and 'framework' in rec:
                print(f"      Framework: {rec['framework']}")
    
    # Generate vulnerability heatmap data
    print(f"\n{Fore.CYAN}🗺️  VULNERABILITY HEATMAP{Style.RESET_ALL}")
    directory_vulns, directory_files = vulnerability_analytics.calculate_vulnerability_density()
    
    # Sort directories by vulnerability count
    sorted_dirs = sorted(directory_vulns.items(), key=lambda x: x[1], reverse=True)[:10]
    
    for directory, vuln_count in sorted_dirs:
        file_count = directory_files.get(directory, 1)
        density = vuln_count / file_count
        
        # Create visual heatmap
        heat_level = min(int(density * 3), 5)
        heat_bar = '█' * heat_level + '░' * (5 - heat_level)
        
        print(f"   {heat_bar} {directory}")
        print(f"      {vuln_count} vulnerabilities in {file_count} files (density: {density:.1f})")
    
    print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")

def analyze_critical_paths():
    """Analyze critical paths and vulnerability chains"""
    if not vulnerability_analytics.vulnerability_data:
        return {}
    
    # Performance optimization for large datasets
    total_vulns = len(vulnerability_analytics.vulnerability_data)
    if total_vulns > 1000:
        # Skip intensive critical path analysis for large datasets
        return {
            'vulnerability_chains': [],
            'critical_paths': [],
            'total_chains': 0,
            'total_critical_paths': 0
        }
    
    critical_paths = []
    vulnerability_chains = []
    
    # Group vulnerabilities by file
    file_vulnerabilities = defaultdict(list)
    for vuln_data in vulnerability_analytics.vulnerability_data:
        file_vulnerabilities[vuln_data['file_path']].append(vuln_data['vulnerability'])
    
    # Analyze each file for critical paths
    for file_path, vulnerabilities in file_vulnerabilities.items():
        # Look for vulnerability chains (user input -> dangerous sink)
        has_user_input = any(
            vuln.get('context_analysis', {}).get('user_input_proximity', 0) > 0 
            for vuln in vulnerabilities
        )
        
        has_dangerous_sink = any(
            vuln.get('context_analysis', {}).get('vulnerability_chain_detected', False)
            for vuln in vulnerabilities
        )
        
        if has_user_input and has_dangerous_sink:
            # Calculate chain risk
            chain_risk = sum(vuln.get('risk_score', 0) for vuln in vulnerabilities)
            user_input_vulns = [v for v in vulnerabilities if v.get('context_analysis', {}).get('user_input_proximity', 0) > 0]
            sink_vulns = [v for v in vulnerabilities if v.get('context_analysis', {}).get('vulnerability_chain_detected', False)]
            
            vulnerability_chains.append({
                'file_path': file_path,
                'chain_risk': chain_risk,
                'user_input_vulnerabilities': user_input_vulns,
                'sink_vulnerabilities': sink_vulns,
                'total_vulnerabilities': len(vulnerabilities)
            })
        
        # Identify critical paths (high-risk execution paths)
        high_risk_vulns = [v for v in vulnerabilities if v.get('risk_score', 0) >= 7.0]
        if high_risk_vulns:
            avg_execution_prob = sum(
                v.get('context_analysis', {}).get('execution_probability', 0) 
                for v in high_risk_vulns
            ) / len(high_risk_vulns)
            
            critical_paths.append({
                'file_path': file_path,
                'high_risk_count': len(high_risk_vulns),
                'avg_execution_probability': avg_execution_prob,
                'max_risk_score': max(v.get('risk_score', 0) for v in high_risk_vulns),
                'vulnerabilities': high_risk_vulns
            })
    
    # Sort by risk
    vulnerability_chains.sort(key=lambda x: x['chain_risk'], reverse=True)
    critical_paths.sort(key=lambda x: (x['max_risk_score'], x['avg_execution_probability']), reverse=True)
    
    return {
        'vulnerability_chains': vulnerability_chains,
        'critical_paths': critical_paths,
        'total_chains': len(vulnerability_chains),
        'total_critical_paths': len(critical_paths)
    }

def interactive_mode(findings, vulnerabilities):
    """Interactive mode with preview and filtering options"""
    if not RICH_AVAILABLE:
        print(f"{Fore.YELLOW}Interactive mode requires Rich library. Install with: pip install rich{Style.RESET_ALL}")
        return
    
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.prompt import Prompt, Confirm
    from rich.text import Text
    from rich.columns import Columns
    
    console = Console()
    
    console.print(Panel(Text("🔍 Interactive Mode - Preview and Filter Results", style="bold cyan"), 
                       title="FerretJS Interactive", border_style="cyan"))
    
    # Create filtered copies
    filtered_findings = list(findings)
    filtered_vulnerabilities = list(vulnerabilities)
    
    while True:
        console.print(f"\n[bold green]📊 Current Results:[/bold green]")
        console.print(f"  • Total Findings: {len(filtered_findings)}")
        console.print(f"  • Total Vulnerabilities: {len(filtered_vulnerabilities)}")
        
        if filtered_vulnerabilities:
            # Show vulnerability severity breakdown
            severity_counts = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0}
            for _, _, _, severity in filtered_vulnerabilities:
                severity_counts[severity] = severity_counts.get(severity, 0) + 1
            
            console.print(f"  • Critical: [bold red]{severity_counts['critical']}[/bold red]")
            console.print(f"  • High: [bold yellow]{severity_counts['high']}[/bold yellow]")
            console.print(f"  • Medium: {severity_counts['medium']}")
            console.print(f"  • Low: {severity_counts['low']}")
        
        console.print(f"\n[bold yellow]🔧 Interactive Options:[/bold yellow]")
        console.print("  1. Preview findings (first 20)")
        console.print("  2. Filter by severity (vulnerabilities only)")
        console.print("  3. Filter by file pattern")
        console.print("  4. Filter by finding type")
        console.print("  5. Search in findings")
        console.print("  6. Reset filters")
        console.print("  7. Export current results")
        console.print("  8. Exit interactive mode")
        
        choice = Prompt.ask("Choose an option", choices=['1', '2', '3', '4', '5', '6', '7', '8'], default='1')
        
        if choice == '1':
            # Preview findings
            preview_findings(console, filtered_findings, filtered_vulnerabilities)
        
        elif choice == '2':
            # Filter by severity
            severity = Prompt.ask("Filter by severity", choices=['critical', 'high', 'medium', 'low', 'all'], default='all')
            if severity != 'all':
                filtered_vulnerabilities = [(label, value, location, sev) for label, value, location, sev in filtered_vulnerabilities if sev == severity]
                console.print(f"[green]Filtered to {len(filtered_vulnerabilities)} vulnerabilities with {severity} severity[/green]")
        
        elif choice == '3':
            # Filter by file pattern
            pattern = Prompt.ask("Enter file pattern (e.g., *.min.js, */components/*)", default="*")
            import fnmatch
            if pattern != "*":
                filtered_findings = [(label, value, location) for label, value, location in filtered_findings if fnmatch.fnmatch(location, pattern)]
                filtered_vulnerabilities = [(label, value, location, sev) for label, value, location, sev in filtered_vulnerabilities if fnmatch.fnmatch(location, pattern)]
                console.print(f"[green]Filtered to {len(filtered_findings)} findings and {len(filtered_vulnerabilities)} vulnerabilities matching '{pattern}'[/green]")
        
        elif choice == '4':
            # Filter by finding type
            available_types = list(set(label.split(':')[0] for label, _, _ in filtered_findings))
            if available_types:
                console.print(f"Available types: {', '.join(available_types)}")
                finding_type = Prompt.ask("Enter finding type to filter by", default="all")
                if finding_type != "all":
                    filtered_findings = [(label, value, location) for label, value, location in filtered_findings if finding_type.lower() in label.lower()]
                    console.print(f"[green]Filtered to {len(filtered_findings)} findings of type '{finding_type}'[/green]")
        
        elif choice == '5':
            # Search in findings
            search_term = Prompt.ask("Enter search term")
            if search_term:
                filtered_findings = [(label, value, location) for label, value, location in filtered_findings 
                                   if search_term.lower() in label.lower() or search_term.lower() in value.lower() or search_term.lower() in location.lower()]
                filtered_vulnerabilities = [(label, value, location, sev) for label, value, location, sev in filtered_vulnerabilities 
                                          if search_term.lower() in label.lower() or search_term.lower() in value.lower() or search_term.lower() in location.lower()]
                console.print(f"[green]Filtered to {len(filtered_findings)} findings and {len(filtered_vulnerabilities)} vulnerabilities containing '{search_term}'[/green]")
        
        elif choice == '6':
            # Reset filters
            filtered_findings = list(findings)
            filtered_vulnerabilities = list(vulnerabilities)
            console.print("[green]Filters reset - showing all results[/green]")
        
        elif choice == '7':
            # Export current results
            export_format = Prompt.ask("Export format", choices=['txt', 'json', 'csv'], default='txt')
            export_results(console, filtered_findings, filtered_vulnerabilities, export_format)
        
        elif choice == '8':
            console.print("[cyan]Exiting interactive mode...[/cyan]")
            break

def preview_findings(console, findings, vulnerabilities):
    """Preview findings in a formatted table"""
    from rich.table import Table
    
    # Preview regular findings
    if findings:
        table = Table(title="🔍 Findings Preview (First 20)", show_header=True, header_style="bold magenta")
        table.add_column("Type", style="cyan", width=25)
        table.add_column("Value", style="yellow", width=40)
        table.add_column("Location", style="green", width=30)
        
        for label, value, location in findings[:20]:
            # Truncate long values
            display_value = value[:37] + "..." if len(value) > 40 else value
            display_location = location.split('/')[-1] if len(location) > 27 else location
            table.add_row(label, display_value, display_location)
        
        console.print(table)
    
    # Preview vulnerabilities
    if vulnerabilities:
        table = Table(title="⚠️ Vulnerabilities Preview (First 20)", show_header=True, header_style="bold red")
        table.add_column("Type", style="cyan", width=25)
        table.add_column("Value", style="yellow", width=30)
        table.add_column("Location", style="green", width=25)
        table.add_column("Severity", style="red", width=10)
        
        for label, value, location, severity in vulnerabilities[:20]:
            # Truncate long values
            display_value = value[:27] + "..." if len(value) > 30 else value
            display_location = location.split('/')[-1] if len(location) > 22 else location
            
            # Color code severity
            severity_color = {
                'critical': 'bold red',
                'high': 'bold yellow',
                'medium': 'yellow',
                'low': 'green'
            }.get(severity, 'white')
            
            table.add_row(label, display_value, display_location, f"[{severity_color}]{severity}[/{severity_color}]")
        
        console.print(table)
    
    if not findings and not vulnerabilities:
        console.print("[yellow]No findings to preview[/yellow]")

def export_results(console, findings, vulnerabilities, format_type):
    """Export filtered results to specified format"""
    import json
    import csv
    from datetime import datetime
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if format_type == 'txt':
        filename = f"ferretjs_results_{timestamp}.txt"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"FerretJS Results Export - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 60 + "\n\n")
            
            f.write(f"FINDINGS ({len(findings)}):\n")
            f.write("-" * 40 + "\n")
            for label, value, location in findings:
                f.write(f"Type: {label}\n")
                f.write(f"Value: {value}\n")
                f.write(f"Location: {location}\n")
                f.write("-" * 40 + "\n")
            
            f.write(f"\nVULNERABILITIES ({len(vulnerabilities)}):\n")
            f.write("-" * 40 + "\n")
            for label, value, location, severity in vulnerabilities:
                f.write(f"Type: {label}\n")
                f.write(f"Value: {value}\n")
                f.write(f"Location: {location}\n")
                f.write(f"Severity: {severity}\n")
                f.write("-" * 40 + "\n")
    
    elif format_type == 'json':
        filename = f"ferretjs_results_{timestamp}.json"
        data = {
            'export_time': datetime.now().isoformat(),
            'findings': [{'type': label, 'value': value, 'location': location} for label, value, location in findings],
            'vulnerabilities': [{'type': label, 'value': value, 'location': location, 'severity': severity} for label, value, location, severity in vulnerabilities]
        }
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    elif format_type == 'csv':
        filename = f"ferretjs_results_{timestamp}.csv"
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Type', 'Value', 'Location', 'Severity', 'Category'])
            
            for label, value, location in findings:
                writer.writerow([label, value, location, '', 'Finding'])
            
            for label, value, location, severity in vulnerabilities:
                writer.writerow([label, value, location, severity, 'Vulnerability'])
    
    console.print(f"[green]Results exported to {filename}[/green]")

def generate_smart_recommendations():
    """Generate smart recommendations for ESLint rules and security configurations"""
    if not vulnerability_analytics.vulnerability_data:
        return []
    
    recommendations = []
    
    # Analyze vulnerability patterns to suggest ESLint rules
    vulnerability_types = defaultdict(int)
    framework_vulns = defaultdict(int)
    file_types = defaultdict(int)
    
    for vuln_data in vulnerability_analytics.vulnerability_data:
        vuln = vuln_data['vulnerability']
        file_path = vuln_data['file_path']
        
        # Count vulnerability types
        vuln_name = vuln.get('name', '')
        vulnerability_types[vuln_name] += 1
        
        # Count framework-specific vulnerabilities
        framework = vuln.get('context_analysis', {}).get('framework_context', 'vanilla')
        if framework != 'vanilla':
            framework_vulns[framework] += 1
        
        # Count file types
        if '.min.js' in file_path:
            file_types['minified'] += 1
        elif '/node_modules/' in file_path:
            file_types['dependencies'] += 1
        elif any(ext in file_path for ext in ['.jsx', '.tsx']):
            file_types['react'] += 1
        elif '.vue' in file_path:
            file_types['vue'] += 1
        else:
            file_types['javascript'] += 1
    
    # Generate ESLint rule recommendations
    eslint_rules = []
    
    # Check for common vulnerability patterns
    if vulnerability_types.get('eval() Usage', 0) > 0:
        eslint_rules.append({
            'rule': 'no-eval',
            'severity': 'error',
            'reason': f"Found {vulnerability_types['eval() Usage']} eval() usage vulnerabilities",
            'description': 'Disallow the use of eval() to prevent code injection attacks'
        })
    
    if vulnerability_types.get('innerHTML Assignment', 0) > 0:
        eslint_rules.append({
            'rule': 'no-unsanitized/property',
            'severity': 'error',
            'reason': f"Found {vulnerability_types['innerHTML Assignment']} innerHTML assignment vulnerabilities",
            'description': 'Disallow unsanitized code in innerHTML assignments'
        })
    
    if vulnerability_types.get('document.write() Usage', 0) > 0:
        eslint_rules.append({
            'rule': 'no-unsanitized/method',
            'severity': 'error',
            'reason': f"Found {vulnerability_types['document.write() Usage']} document.write() vulnerabilities",
            'description': 'Disallow unsanitized code in document.write() and similar methods'
        })
    
    # React-specific rules
    if framework_vulns.get('react', 0) > 0 or file_types.get('react', 0) > 0:
        eslint_rules.extend([
            {
                'rule': 'react/no-danger',
                'severity': 'error',
                'reason': 'React vulnerabilities detected',
                'description': 'Disallow dangerous JSX props (dangerouslySetInnerHTML)'
            },
            {
                'rule': 'react/jsx-no-target-blank',
                'severity': 'error',
                'reason': 'Prevent target="_blank" vulnerabilities',
                'description': 'Disallow target="_blank" without rel="noopener noreferrer"'
            }
        ])
    
    # Vue-specific rules
    if framework_vulns.get('vue', 0) > 0 or file_types.get('vue', 0) > 0:
        eslint_rules.extend([
            {
                'rule': 'vue/no-v-html',
                'severity': 'error',
                'reason': 'Vue.js vulnerabilities detected',
                'description': 'Disallow use of v-html directive to prevent XSS'
            }
        ])
    
    # Security configuration recommendations
    security_configs = []
    
    # Content Security Policy recommendations
    if vulnerability_types.get('eval() Usage', 0) > 0:
        security_configs.append({
            'type': 'CSP',
            'directive': 'script-src',
            'value': "'self' 'unsafe-inline'",
            'recommendation': "Remove 'unsafe-eval' from script-src directive",
            'reason': 'eval() usage detected - CSP can help prevent code injection'
        })
    
    if vulnerability_types.get('innerHTML Assignment', 0) > 0:
        security_configs.append({
            'type': 'CSP',
            'directive': 'script-src',
            'value': "'self'",
            'recommendation': "Avoid 'unsafe-inline' in script-src directive",
            'reason': 'innerHTML assignments detected - strict CSP helps prevent XSS'
        })
    
    # Webpack security recommendations
    if file_types.get('minified', 0) > 0:
        security_configs.append({
            'type': 'Webpack',
            'setting': 'devtool',
            'value': 'source-map',
            'recommendation': 'Use production-safe source maps',
            'reason': 'Minified files detected - ensure source maps don\'t expose sensitive info'
        })
    
    # Package.json security recommendations
    if file_types.get('dependencies', 0) > 0:
        security_configs.append({
            'type': 'Package Security',
            'setting': 'npm audit',
            'value': 'npm audit --audit-level=moderate',
            'recommendation': 'Run npm audit regularly to check for vulnerable dependencies',
            'reason': 'Node modules vulnerabilities detected'
        })
    
    # TypeScript recommendations
    if any('.ts' in path for vuln_data in vulnerability_analytics.vulnerability_data for path in [vuln_data['file_path']]):
        security_configs.append({
            'type': 'TypeScript',
            'setting': 'strict',
            'value': 'true',
            'recommendation': 'Enable strict mode in TypeScript configuration',
            'reason': 'TypeScript files detected - strict mode helps prevent type-related vulnerabilities'
        })
    
    # Build general recommendations
    total_vulns = len(vulnerability_analytics.vulnerability_data)
    critical_vulns = len([v for v in vulnerability_analytics.vulnerability_data if v['vulnerability'].get('severity') == 'critical'])
    high_vulns = len([v for v in vulnerability_analytics.vulnerability_data if v['vulnerability'].get('severity') == 'high'])
    
    recommendations.append({
        'category': 'ESLint Rules',
        'rules': eslint_rules,
        'priority': 'high' if critical_vulns > 0 else 'medium' if high_vulns > 0 else 'low'
    })
    
    recommendations.append({
        'category': 'Security Configuration',
        'configs': security_configs,
        'priority': 'high' if critical_vulns > 0 else 'medium'
    })
    
    # Pre-commit hooks recommendations
    if total_vulns > 5:
        recommendations.append({
            'category': 'Development Workflow',
            'suggestions': [
                {
                    'tool': 'pre-commit',
                    'config': 'ESLint + Security plugins',
                    'command': 'npx eslint --ext .js,.jsx,.ts,.tsx src/',
                    'reason': f'{total_vulns} vulnerabilities found - automated checking recommended'
                },
                {
                    'tool': 'husky',
                    'config': 'Pre-commit hooks',
                    'command': 'npm install --save-dev husky lint-staged',
                    'reason': 'Prevent vulnerable code from being committed'
                }
            ],
            'priority': 'medium'
        })
    
    return recommendations

def display_smart_recommendations():
    """Display smart recommendations for ESLint rules and security configurations"""
    recommendations = generate_smart_recommendations()
    
    if not recommendations:
        return
    
    print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}💡 SMART SECURITY RECOMMENDATIONS{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    
    for rec in recommendations:
        category = rec['category']
        priority = rec['priority']
        priority_color = {'high': Fore.RED, 'medium': Fore.YELLOW, 'low': Fore.GREEN}.get(priority, Fore.WHITE)
        
        print(f"\n{priority_color}🔧 {category.upper()} [{priority.upper()} PRIORITY]{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'─' * 50}{Style.RESET_ALL}")
        
        if category == 'ESLint Rules':
            rules = rec.get('rules', [])
            if rules:
                print(f"{Fore.GREEN}Recommended .eslintrc.js configuration:{Style.RESET_ALL}")
                print(f"{Fore.CYAN}module.exports = {{{Style.RESET_ALL}")
                print(f"{Fore.CYAN}  rules: {{{Style.RESET_ALL}")
                
                for rule in rules:
                    print(f"{Fore.CYAN}    '{rule['rule']}': '{rule['severity']}', // {rule['description']}{Style.RESET_ALL}")
                
                print(f"{Fore.CYAN}  }},{Style.RESET_ALL}")
                print(f"{Fore.CYAN}  plugins: ['no-unsanitized', 'react', 'vue']{Style.RESET_ALL}")
                print(f"{Fore.CYAN}}};{Style.RESET_ALL}")
                
                print(f"\n{Fore.YELLOW}Installation command:{Style.RESET_ALL}")
                print(f"{Fore.WHITE}npm install --save-dev eslint eslint-plugin-no-unsanitized eslint-plugin-react eslint-plugin-vue{Style.RESET_ALL}")
        
        elif category == 'Security Configuration':
            configs = rec.get('configs', [])
            if configs:
                for config in configs:
                    # Handle both 'setting' and 'directive' keys
                    setting_key = config.get('setting') or config.get('directive', 'configuration')
                    print(f"{Fore.GREEN}• {config['type']} - {setting_key}:{Style.RESET_ALL}")
                    print(f"  Recommendation: {config['recommendation']}")
                    print(f"  Reason: {config['reason']}")
                    if 'value' in config:
                        print(f"  Example: {config['value']}")
                    print()
        
        elif category == 'Development Workflow':
            suggestions = rec.get('suggestions', [])
            if suggestions:
                for suggestion in suggestions:
                    print(f"{Fore.GREEN}• {suggestion['tool']}:{Style.RESET_ALL}")
                    print(f"  Configuration: {suggestion['config']}")
                    print(f"  Command: {Fore.CYAN}{suggestion['command']}{Style.RESET_ALL}")
                    print(f"  Reason: {suggestion['reason']}")
                    print()
    
    print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")

def export_to_sarif(findings, vulnerabilities, output_file="ferretjs_export.sarif"):
    """Export results to SARIF format for CI/CD integration"""
    import json
    import uuid
    from datetime import datetime
    
    # SARIF schema structure
    sarif_report = {
        "version": "2.1.0",
        "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "FerretJS",
                        "version": "2.1",
                        "informationUri": "https://github.com/s0md3v/ferretjs",
                        "rules": []
                    }
                },
                "results": [],
                "invocation": {
                    "startTimeUtc": datetime.utcnow().isoformat() + "Z",
                    "executionSuccessful": True
                }
            }
        ]
    }
    
    rule_ids = set()
    
    # Process vulnerabilities
    for vuln_label, vuln_value, vuln_location, vuln_severity in vulnerabilities:
        rule_id = vuln_label.replace(" ", "_").replace(":", "_").lower()
        rule_ids.add(rule_id)
        
        # Map severity to SARIF levels
        sarif_level = {
            'critical': 'error',
            'high': 'error',
            'medium': 'warning',
            'low': 'note',
            'info': 'note'
        }.get(vuln_severity, 'warning')
        
        result = {
            "ruleId": rule_id,
            "message": {
                "text": f"{vuln_label}: {vuln_value}"
            },
            "level": sarif_level,
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {
                            "uri": vuln_location
                        }
                    }
                }
            ]
        }
        
        sarif_report["runs"][0]["results"].append(result)
    
    # Process regular findings
    for finding_label, finding_value, finding_location in findings:
        if not finding_label.startswith("Vulnerability:"):
            rule_id = finding_label.replace(" ", "_").replace(":", "_").lower()
            rule_ids.add(rule_id)
            
            result = {
                "ruleId": rule_id,
                "message": {
                    "text": f"{finding_label}: {finding_value}"
                },
                "level": "note",
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {
                                "uri": finding_location
                            }
                        }
                    }
                ]
            }
            
            sarif_report["runs"][0]["results"].append(result)
    
    # Add rule definitions
    for rule_id in rule_ids:
        rule_name = rule_id.replace("_", " ").title()
        rule = {
            "id": rule_id,
            "name": rule_name,
            "shortDescription": {
                "text": f"FerretJS {rule_name} Detection"
            },
            "fullDescription": {
                "text": f"This rule detects {rule_name.lower()} in JavaScript files"
            }
        }
        sarif_report["runs"][0]["tool"]["driver"]["rules"].append(rule)
    
    # Write SARIF file
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(sarif_report, f, indent=2, ensure_ascii=False)
    
    print(f"{Fore.GREEN}✓ SARIF report exported to {output_file}{Style.RESET_ALL}")
    return output_file

def export_to_csv(findings, vulnerabilities, output_file="ferretjs_export.csv"):
    """Export results to CSV format for CI/CD integration"""
    import csv
    from datetime import datetime
    
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        
        # Write header
        writer.writerow([
            'Type', 'Category', 'Severity', 'Message', 'Value', 'Location', 'Timestamp'
        ])
        
        timestamp = datetime.now().isoformat()
        
        # Write vulnerabilities
        for vuln_label, vuln_value, vuln_location, vuln_severity in vulnerabilities:
            writer.writerow([
                'Vulnerability',
                vuln_label,
                vuln_severity,
                f"{vuln_label} detected",
                vuln_value,
                vuln_location,
                timestamp
            ])
        
        # Write regular findings
        for finding_label, finding_value, finding_location in findings:
            if not finding_label.startswith("Vulnerability:"):
                writer.writerow([
                    'Finding',
                    finding_label,
                    'info',
                    f"{finding_label} found",
                    finding_value,
                    finding_location,
                    timestamp
                ])
    
    print(f"{Fore.GREEN}✓ CSV report exported to {output_file}{Style.RESET_ALL}")
    return output_file

def export_to_json(findings, vulnerabilities, output_file="ferretjs_export.json"):
    """Export results to JSON format for CI/CD integration"""
    import json
    from datetime import datetime
    
    # Calculate summary statistics
    total_findings = len(findings)
    total_vulnerabilities = len(vulnerabilities)
    
    severity_counts = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0, 'info': 0}
    for _, _, _, severity in vulnerabilities:
        severity_counts[severity] = severity_counts.get(severity, 0) + 1
    
    # Get recommendations
    recommendations = generate_smart_recommendations()
    
    # Build JSON structure
    export_data = {
        "scan_info": {
            "timestamp": datetime.now().isoformat(),
            "tool": "FerretJS",
            "version": "2.1",
            "scan_type": "JavaScript Security Analysis"
        },
        "summary": {
            "total_findings": total_findings,
            "total_vulnerabilities": total_vulnerabilities,
            "severity_distribution": severity_counts,
            "risk_level": "high" if severity_counts['critical'] > 0 else "medium" if severity_counts['high'] > 0 else "low"
        },
        "vulnerabilities": [
            {
                "id": f"vuln_{i}",
                "type": vuln_label,
                "severity": vuln_severity,
                "description": f"{vuln_label} detected in {vuln_location}",
                "value": vuln_value,
                "location": vuln_location,
                "category": "security"
            }
            for i, (vuln_label, vuln_value, vuln_location, vuln_severity) in enumerate(vulnerabilities)
        ],
        "findings": [
            {
                "id": f"finding_{i}",
                "type": finding_label,
                "severity": "info",
                "description": f"{finding_label} found in {finding_location}",
                "value": finding_value,
                "location": finding_location,
                "category": "information"
            }
            for i, (finding_label, finding_value, finding_location) in enumerate(findings)
            if not finding_label.startswith("Vulnerability:")
        ],
        "recommendations": recommendations
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, indent=2, ensure_ascii=False)
    
    print(f"{Fore.GREEN}✓ JSON report exported to {output_file}{Style.RESET_ALL}")
    return output_file

def export_results_cicd(findings, vulnerabilities, format_type, output_file=None):
    """Export results in specified format for CI/CD integration"""
    if not output_file:
        output_file = f"ferretjs_export.{format_type}"
    
    print(f"\n{Fore.CYAN}📤 Exporting results to {format_type.upper()} format...{Style.RESET_ALL}")
    
    if format_type == 'sarif':
        return export_to_sarif(findings, vulnerabilities, output_file)
    elif format_type == 'csv':
        return export_to_csv(findings, vulnerabilities, output_file)
    elif format_type == 'json':
        return export_to_json(findings, vulnerabilities, output_file)
    else:
        print(f"{Fore.RED}❌ Unsupported export format: {format_type}{Style.RESET_ALL}")
        return None

def display_risk_dashboard():
    """Display comprehensive risk assessment dashboard"""
    if not vulnerability_analytics.vulnerability_data:
        return
    
    print(f"\n{Fore.RED}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}⚠️  RISK ASSESSMENT DASHBOARD{Style.RESET_ALL}")
    print(f"{Fore.RED}{'='*60}{Style.RESET_ALL}")
    
    # Overall risk metrics
    total_vulns = len(vulnerability_analytics.vulnerability_data)
    
    # Performance optimization for large datasets
    if total_vulns > 1000:
        print(f"{Fore.YELLOW}Large dataset detected ({total_vulns} vulnerabilities). Showing basic risk dashboard only...{Style.RESET_ALL}")
        
        # Basic severity counting without intensive processing
        severity_counts = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0}
        for vuln_data in vulnerability_analytics.vulnerability_data:
            severity = vuln_data['vulnerability'].get('severity', 'low')
            if severity in severity_counts:
                severity_counts[severity] += 1
        
        print(f"\n{Fore.CYAN}📊 BASIC RISK METRICS{Style.RESET_ALL}")
        print(f"   Total Vulnerabilities: {total_vulns}")
        print(f"   Critical Vulnerabilities: {Fore.RED}{severity_counts['critical']}{Style.RESET_ALL}")
        print(f"   High Vulnerabilities: {Fore.YELLOW}{severity_counts['high']}{Style.RESET_ALL}")
        print(f"   Medium Vulnerabilities: {severity_counts['medium']}")
        print(f"   Low Vulnerabilities: {severity_counts['low']}")
        
        # Top risk files (limited processing)
        file_counts = defaultdict(int)
        for vuln_data in vulnerability_analytics.vulnerability_data:
            file_counts[vuln_data['file_path']] += 1
        
        print(f"\n{Fore.YELLOW}🎯 TOP FILES BY VULNERABILITY COUNT{Style.RESET_ALL}")
        sorted_files = sorted(file_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        for i, (file_path, count) in enumerate(sorted_files, 1):
            print(f"   {i}. {file_path}: {count} vulnerabilities")
        
        print(f"\n{Fore.RED}{'='*60}{Style.RESET_ALL}")
        return
    
    # Analyze critical paths for smaller datasets
    critical_analysis = analyze_critical_paths()
    
    critical_vulns = len([v for v in vulnerability_analytics.vulnerability_data if v['vulnerability'].get('severity') == 'critical'])
    high_vulns = len([v for v in vulnerability_analytics.vulnerability_data if v['vulnerability'].get('severity') == 'high'])
    
    # Risk score distribution
    risk_scores = [v['vulnerability'].get('risk_score', 0) for v in vulnerability_analytics.vulnerability_data]
    avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0
    max_risk = max(risk_scores) if risk_scores else 0
    
    # Execution probability analysis
    exec_probs = [v['vulnerability'].get('context_analysis', {}).get('execution_probability', 0) for v in vulnerability_analytics.vulnerability_data]
    avg_exec_prob = sum(exec_probs) / len(exec_probs) if exec_probs else 0
    
    print(f"\n{Fore.CYAN}📊 OVERALL RISK METRICS{Style.RESET_ALL}")
    print(f"   Total Vulnerabilities: {total_vulns}")
    print(f"   Critical Vulnerabilities: {Fore.RED}{critical_vulns}{Style.RESET_ALL}")
    print(f"   High Vulnerabilities: {Fore.YELLOW}{high_vulns}{Style.RESET_ALL}")
    print(f"   Average Risk Score: {avg_risk:.2f}/10")
    print(f"   Maximum Risk Score: {max_risk:.2f}/10")
    print(f"   Average Execution Probability: {avg_exec_prob:.2f}")
    
    # Risk distribution
    risk_ranges = {'0-3': 0, '3-5': 0, '5-7': 0, '7-8.5': 0, '8.5-10': 0}
    for score in risk_scores:
        if score <= 3:
            risk_ranges['0-3'] += 1
        elif score <= 5:
            risk_ranges['3-5'] += 1
        elif score <= 7:
            risk_ranges['5-7'] += 1
        elif score <= 8.5:
            risk_ranges['7-8.5'] += 1
        else:
            risk_ranges['8.5-10'] += 1
    
    print(f"\n{Fore.BLUE}📈 RISK SCORE DISTRIBUTION{Style.RESET_ALL}")
    for range_key, count in risk_ranges.items():
        percentage = round((count / total_vulns) * 100, 1) if total_vulns > 0 else 0
        color = Fore.GREEN if range_key in ['0-3', '3-5'] else Fore.YELLOW if range_key == '5-7' else Fore.RED
        print(f"   {color}{range_key}: {count} ({percentage}%){Style.RESET_ALL}")
    
    # Vulnerability chains
    if critical_analysis['vulnerability_chains']:
        print(f"\n{Fore.RED}🔗 VULNERABILITY CHAINS (Input → Sink){Style.RESET_ALL}")
        print(f"   Found {critical_analysis['total_chains']} potential attack chains")
        
        for i, chain in enumerate(critical_analysis['vulnerability_chains'][:5], 1):
            print(f"   {i}. {chain['file_path']}")
            print(f"      Chain Risk: {chain['chain_risk']:.1f}")
            print(f"      Vulnerabilities: {chain['total_vulnerabilities']}")
            print(f"      Input Sources: {len(chain['user_input_vulnerabilities'])}")
            print(f"      Dangerous Sinks: {len(chain['sink_vulnerabilities'])}")
    
    # Critical paths
    if critical_analysis['critical_paths']:
        print(f"\n{Fore.RED}🛤️  CRITICAL EXECUTION PATHS{Style.RESET_ALL}")
        print(f"   Found {critical_analysis['total_critical_paths']} critical paths")
        
        for i, path in enumerate(critical_analysis['critical_paths'][:5], 1):
            print(f"   {i}. {path['file_path']}")
            print(f"      Max Risk Score: {path['max_risk_score']:.1f}")
            print(f"      High-Risk Vulnerabilities: {path['high_risk_count']}")
            print(f"      Execution Probability: {path['avg_execution_probability']:.2f}")
    
    # Framework risk analysis
    framework_risks = defaultdict(list)
    for vuln_data in vulnerability_analytics.vulnerability_data:
        framework = vuln_data['vulnerability'].get('context_analysis', {}).get('framework_context', 'vanilla')
        if framework != 'vanilla':
            framework_risks[framework].append(vuln_data['vulnerability'].get('risk_score', 0))
    
    if framework_risks:
        print(f"\n{Fore.CYAN}🔧 FRAMEWORK RISK ANALYSIS{Style.RESET_ALL}")
        for framework, scores in sorted(framework_risks.items(), key=lambda x: sum(x[1]), reverse=True):
            avg_risk = sum(scores) / len(scores)
            max_risk = max(scores)
            high_risk_count = len([s for s in scores if s >= 7.0])
            
            color = Fore.RED if avg_risk >= 7 else Fore.YELLOW if avg_risk >= 5 else Fore.GREEN
            print(f"   {color}{framework}:{Style.RESET_ALL}")
            print(f"      Average Risk: {avg_risk:.2f}")
            print(f"      Maximum Risk: {max_risk:.2f}")
            print(f"      High-Risk Count: {high_risk_count}")
    
    # Top risk files
    file_risks = defaultdict(list)
    for vuln_data in vulnerability_analytics.vulnerability_data:
        file_risks[vuln_data['file_path']].append(vuln_data['vulnerability'].get('risk_score', 0))
    
    print(f"\n{Fore.YELLOW}🎯 TOP RISK FILES{Style.RESET_ALL}")
    sorted_files = sorted(file_risks.items(), key=lambda x: max(x[1]), reverse=True)[:10]
    
    for i, (file_path, scores) in enumerate(sorted_files, 1):
        avg_risk = sum(scores) / len(scores)
        max_risk = max(scores)
        vuln_count = len(scores)
        
        color = Fore.RED if max_risk >= 8 else Fore.YELLOW if max_risk >= 6 else Fore.GREEN
        print(f"   {i}. {color}{file_path}{Style.RESET_ALL}")
        print(f"      Max Risk: {max_risk:.1f}, Avg Risk: {avg_risk:.1f}, Vulns: {vuln_count}")
    
    print(f"\n{Fore.RED}{'='*60}{Style.RESET_ALL}")

def setup_logging(url=None):
    """Setup logging configuration with timestamped filename"""
    if debug_mode and url:
        # Extract domain from URL
        from urllib.parse import urlparse
        from datetime import datetime
        
        domain = urlparse(url).netloc.replace(':', '_').replace('.', '_')
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        debug_filename = f"ferretjs_debug_{domain}_{timestamp}.log"
        
        logging.basicConfig(
            level=logging.DEBUG,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(debug_filename),
                logging.StreamHandler()
            ]
        )
        
        log_info(f"Debug logging enabled: {debug_filename}")
        return debug_filename
    elif debug_mode:
        # Fallback to generic filename if no URL provided
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        debug_filename = f"ferretjs_debug_{timestamp}.log"
        
        logging.basicConfig(
            level=logging.DEBUG,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(debug_filename),
                logging.StreamHandler()
            ]
        )
        
        log_info(f"Debug logging enabled: {debug_filename}")
        return debug_filename
    else:
        logging.basicConfig(level=logging.INFO)
        return None

def get_website_name(url):
    """Extract website name from URL for folder naming"""
    try:
        from urllib.parse import urlparse
        import re
        
        parsed_url = urlparse(url)
        domain = parsed_url.netloc
        
        # Remove www. prefix if present
        if domain.startswith('www.'):
            domain = domain[4:]
        
        # Remove port if present
        if ':' in domain:
            domain = domain.split(':')[0]
        
        # Replace dots and other special characters with underscores
        # Keep only alphanumeric characters and underscores
        clean_name = re.sub(r'[^a-zA-Z0-9_]', '_', domain)
        
        # Remove multiple consecutive underscores
        clean_name = re.sub(r'_+', '_', clean_name)
        
        # Remove leading/trailing underscores
        clean_name = clean_name.strip('_')
        
        # Ensure we have a valid folder name
        if not clean_name:
            clean_name = "unknown_website"
        
        return clean_name
    except Exception as e:
        log_error(f"Failed to extract website name from {url}: {e}")
        return "unknown_website"

def get_random_user_agent():
    """Get a random user agent string for requests"""
    import random
    if random_agent_enabled and USER_AGENTS:
        selected_agent = random.choice(USER_AGENTS)
        if debug_mode:
            log_debug(f"Using random User-Agent: {selected_agent[:50]}...")
        return selected_agent
    return HEADERS['User-Agent']

def get_headers():
    """Get headers with appropriate User-Agent (random or default)"""
    headers = HEADERS.copy()
    if random_agent_enabled:
        headers['User-Agent'] = get_random_user_agent()
    return headers

def print_banner():
    """Print the enhanced banner with colors"""
    if RICH_AVAILABLE and console:
        banner_text = fr"""
⡆⣿⣿⣦⠹⣳⣳⣕⢅⠈⢗⢕⢕⢕⢕⢕⢈⢆⠟⠋⠉⠁⠉⠉⠁⠈⠼⢐⢕                                       
⡗⢰⣶⣶⣦⣝⢝⢕⢕⠅⡆⢕⢕⢕⢕⢕⣴⠏⣠⡶⠛⡉⡉⡛⢶⣦⡀⠐⣕
⡝⡄⢻⢟⣿⣿⣷⣕⣕⣅⣿⣔⣕⣵⣵⣿⣿⢠⣿⢠⣮⡈⣌⠨⠅⠹⣷⡀⢱    
⡝⡵⠟⠈⢀⣀⣀⡀⠉⢿⣿⣿⣿⣿⣿⣿⣿⣼⣿⢈⡋⠴⢿⡟⣡⡇⣿⡇⡀    _____                  _      _ ____ 
⡝⠁⣠⣾⠟⡉⡉⡉⠻⣦⣻⣿⣿⣿⣿⣿⣿⣿⣿⣧⠸⣿⣦⣥⣿⡇⡿⣰⢗   |  ___|__ _ __ _ __ ___| |_   | / ___| 
⠁⢰⣿⡏⣴⣌⠈⣌⠡⠈⢻⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣬⣉⣉⣁⣄⢖⢕⢕   | |_ / _ \ '__| '__/ _ \ __|  | \___ \ 
⡀⢻⣿⡇⢙⠁⠴⢿⡟⣡⡆⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣷⣵⣵   |  _|  __/ |  | | |  __/ || |_| |___) | 
⡻⣄⣻⣿⣌⠘⢿⣷⣥⣿⠇⣿⣿⣿⣿⣿⣿⠛⠻⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿   |_|  \___|_|  |_|  \___|\__\___/|____/
⣷⢄⠻⣿⣟⠿⠦⠍⠉⣡⣾⣿⣿⣿⣿⣿⣿⢸⣿⣦⠙⣿⣿⣿⣿⣿⣿⣿⣿   
⡕⡑⣑⣈⣻⢗⢟⢞⢝⣻⣿⣿⣿⣿⣿⣿⣿⠸⣿⠿⠃⣿⣿⣿⣿⣿⣿⡿⠁    
        """
        panel = Panel(
            Align.left(
                Text(banner_text, style="magenta") + 
                Text("\nSHUT UP and --------------> HACKKK", style="bold yellow") +
                Text("\nCreated by Max Muxammil", style="bold white") +
                Text("\nv2.1 - Enhanced with Rich Dashboard, Debug Mode & Visualization\n", style="bold red")
            ),
            title="[bold cyan]FerretJS Scanner[/bold cyan]",
            border_style="magenta"
        )
        console.print(panel)
    else:
        banner = fr"""
{Fore.MAGENTA}
⡆⣿⣿⣦⠹⣳⣳⣕⢅⠈⢗⢕⢕⢕⢕⢕⢈⢆⠟⠋⠉⠁⠉⠉⠁⠈⠼⢐⢕                                       
⡗⢰⣶⣶⣦⣝⢝⢕⢕⠅⡆⢕⢕⢕⢕⢕⣴⠏⣠⡶⠛⡉⡉⡛⢶⣦⡀⠐⣕
⡝⡄⢻⢟⣿⣿⣷⣕⣕⣅⣿⣔⣕⣵⣵⣿⣿⢠⣿⢠⣮⡈⣌⠨⠅⠹⣷⡀⢱    
⡝⡵⠟⠈⢀⣀⣀⡀⠉⢿⣿⣿⣿⣿⣿⣿⣿⣼⣿⢈⡋⠴⢿⡟⣡⡇⣿⡇⡀    _____                  _      _ ____ 
⡝⠁⣠⣾⠟⡉⡉⡉⠻⣦⣻⣿⣿⣿⣿⣿⣿⣿⣿⣧⠸⣿⣦⣥⣿⡇⡿⣰⢗   |  ___|__ _ __ _ __ ___| |_   | / ___| 
⠁⢰⣿⡏⣴⣌⠈⣌⠡⠈⢻⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣬⣉⣉⣁⣄⢖⢕⢕   | |_ / _ \ '__| '__/ _ \ __|  | \___ \ 
⡀⢻⣿⡇⢙⠁⠴⢿⡟⣡⡆⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣷⣵⣵   |  _|  __/ |  | | |  __/ || |_| |___) | 
⡻⣄⣻⣿⣌⠘⢿⣷⣥⣿⠇⣿⣿⣿⣿⣿⣿⠛⠻⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿   |_|  \___|_|  |_|  \___|\__\___/|____/
⣷⢄⠻⣿⣟⠿⠦⠍⠉⣡⣾⣿⣿⣿⣿⣿⣿⢸⣿⣦⠙⣿⣿⣿⣿⣿⣿⣿⣿   
⡕⡑⣑⣈⣻⢗⢟⢞⢝⣻⣿⣿⣿⣿⣿⣿⣿⠸⣿⠿⠃⣿⣿⣿⣿⣿⣿⡿⠁    
    {Fore.YELLOW}SHUT UP and --------------> HACKKK{Style.RESET_ALL}
    {Fore.WHITE}Created by Max Muxammil{Style.RESET_ALL}
    {Fore.RED}v2.1 - Enhanced with Rich Dashboard, Debug Mode & Visualization{Style.RESET_ALL}
"""
        print(banner)

def create_dashboard():
    """Create the interactive dashboard layout"""
    if not RICH_AVAILABLE:
        return None
        
    layout = Layout()
    
    # Split into header and main content
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="main", ratio=1)
    )
    
    # Split main into left and right
    layout["main"].split_row(
        Layout(name="left", ratio=2),
        Layout(name="right", ratio=1)
    )
    
    # Split left into stats and progress
    layout["left"].split_column(
        Layout(name="stats", size=6),
        Layout(name="progress", ratio=1)
    )
    
    # Split right into findings and errors
    layout["right"].split_column(
        Layout(name="findings", ratio=1),
        Layout(name="errors", size=8)
    )
    
    return layout

def update_dashboard(layout):
    """Update dashboard with current state"""
    if not RICH_AVAILABLE or not layout:
        return
        
    stats = dashboard_state.get_stats()
    
    # Header
    layout["header"].update(
        Panel(
            Align.center(Text("FerretJS Enhanced - Real-time Security Scanner", style="bold cyan")),
            style="blue"
        )
    )
    
    # Stats
    stats_table = Table(title="Statistics", show_header=True, header_style="bold magenta")
    stats_table.add_column("Metric", style="cyan")
    stats_table.add_column("Value", style="green")
    
    stats_table.add_row("URLs Processed", f"{stats['processed_urls']}/{stats['total_urls']}")
    stats_table.add_row("Total Findings", str(stats['findings_count']))
    stats_table.add_row("Categories", str(stats['categories_count']))
    stats_table.add_row("Errors", str(stats['errors_count']))
    stats_table.add_row("Elapsed Time", f"{stats['elapsed_time']:.1f}s")
    
    layout["stats"].update(stats_table)
    
    # Progress
    progress_text = Text(dashboard_state.current_task, style="bold yellow")
    layout["progress"].update(Panel(progress_text, title="Current Task", border_style="yellow"))
    
    # Recent Findings
    findings_table = Table(title="Recent Findings", show_header=True, header_style="bold red")
    findings_table.add_column("Category", style="red")
    findings_table.add_column("Count", style="yellow")
    
    for category, count in list(dashboard_state.categories.items())[-10:]:
        findings_table.add_row(category, str(count))
    
    layout["findings"].update(findings_table)
    
    # Recent Errors
    errors_panel = Panel(
        "\n".join(dashboard_state.errors[-5:]) if dashboard_state.errors else "No errors",
        title="Recent Errors",
        border_style="red"
    )
    layout["errors"].update(errors_panel)

def init_progress(total_steps, desc="Processing"):
    """Initialize the global progress bar"""
    global global_progress
    dashboard_state.total_urls = total_steps
    dashboard_state.current_task = desc
    
    if RICH_AVAILABLE:
        return Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeRemainingColumn(),
            console=console
        )
    else:
        if global_progress:
            global_progress.close()
        global_progress = tqdm(total=total_steps, desc=desc, colour='cyan', 
                              bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]')
        return global_progress

def update_progress(message="", step=1):
    """Update the global progress bar with a message"""
    global global_progress
    dashboard_state.current_task = message
    dashboard_state.processed_urls += step
    
    if global_progress:
        global_progress.set_description(message)
        global_progress.update(step)

def log_info(message):
    """Log info message with color"""
    update_progress(f"[+] {message}")

def log_success(message):
    """Log success message with color"""
    update_progress(f"[✓] {message}")

def log_error(message):
    """Log error message with color"""
    update_progress(f"[-] {message}")

def log_warning(message):
    """Log warning message with color"""
    update_progress(f"[!] {message}")

def log_search(message):
    """Log search message with color"""
    update_progress(f"[🔍] {message}")

def log_debug(message):
    """Log debug message with color (only if debug mode is enabled)"""
    if debug_mode:
        update_progress(f"[DEBUG] {message}")

def animate_loading(text, duration=2):
    """Animate loading text"""
    dashboard_state.current_task = text
    if RICH_AVAILABLE and console:
        with console.status(f"[bold cyan]{text}[/bold cyan]") as status:
            time.sleep(duration)
    else:
        chars = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
        end_time = time.time() + duration
        i = 0
        while time.time() < end_time:
            print(f"\r{Fore.YELLOW}{chars[i % len(chars)]} {text}{Style.RESET_ALL}", end="", flush=True)
            time.sleep(0.1)
            i += 1
        print(f"\r{Fore.GREEN}✓ {text} - Complete{Style.RESET_ALL}")

def get_config_file_path():
    """Get the path to the hidden config file"""
    home_dir = Path.home()
    config_file = home_dir / ".ferretjs_config.json"
    return config_file

def save_vt_api_key(api_key):
    """Save VirusTotal API key to hidden config file"""
    config_file = get_config_file_path()
    
    try:
        # Load existing config or create new one
        config = {}
        if config_file.exists():
            with open(config_file, 'r') as f:
                config = json.load(f)
        
        # Update with new API key
        config['virustotal_api_key'] = api_key
        
        # Save config file (hidden on Unix-like systems due to dot prefix)
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        # Set file permissions to be readable only by owner (Unix-like systems)
        if os.name != 'nt':  # Not Windows
            os.chmod(config_file, 0o600)
        
        log_success(f"VirusTotal API key saved to {config_file}")
        return True
        
    except Exception as e:
        log_error(f"Failed to save API key: {e}")
        return False

def load_vt_api_key():
    """Load VirusTotal API key from hidden config file"""
    config_file = get_config_file_path()
    
    try:
        if config_file.exists():
            with open(config_file, 'r') as f:
                config = json.load(f)
            return config.get('virustotal_api_key')
    except Exception as e:
        log_warning(f"Failed to load config file: {e}")
    
    return None

def get_js_bundle_urls(base_url, proxies=None, verify_ssl=True, flaresolverr_url=None, use_cloudscraper=False):
    """Extract JS bundle URLs from the target site"""
    log_info(f"Fetching JS bundle URLs from: {base_url}")
    if proxies:
        log_debug(f"Using proxy for request: {proxies}")
        log_debug(f"SSL verification: {verify_ssl}")
    
    try:
        if flaresolverr_url:
            # Use FlareSolverr
            flare_data = {
                "cmd": "request.get",
                "url": base_url,
                "maxTimeout": 60000
            }
            response = requests.post(f"{flaresolverr_url}/v1", json=flare_data, timeout=60)
            if response.status_code == 200:
                flare_result = response.json()
                if flare_result.get("status") == "ok":
                    html_content = flare_result["solution"]["response"]
                else:
                    log_error(f"FlareSolverr failed: {flare_result.get('message', 'Unknown error')}")
                    return []
            else:
                log_error(f"FlareSolverr request failed with status {response.status_code}")
                return []
        elif use_cloudscraper:
            # Use cloudscraper
            try:
                import cloudscraper
                scraper = cloudscraper.create_scraper()
                response = scraper.get(base_url, proxies=proxies, verify=verify_ssl, timeout=15)
                html_content = response.text
            except ImportError:
                log_error("cloudscraper not installed. Install with: pip install cloudscraper")
                return []
        else:
            # Standard request
            log_debug(f"Making request to {base_url} with proxy={proxies}, verify={verify_ssl}")
            response = requests.get(base_url, headers=get_headers(), proxies=proxies, verify=verify_ssl, timeout=15)
            log_debug(f"Response status: {response.status_code}")
            html_content = response.text
        
        # Extract JS URLs
        js_urls = re.findall(r'src=["\']([^"\']+\.js)["\']', html_content)
        js_urls.extend(re.findall(r'href=["\']([^"\']+\.js)["\']', html_content))
        
        return list(set([urljoin(base_url, u) for u in js_urls]))
        
    except requests.exceptions.SSLError as e:
        log_error(f"SSL Error: {e}. Consider using --no-verify-ssl (use with caution).")
        return []
    except Exception as e:
        log_error(f"Error fetching {base_url}: {e}")
        return []

def fetch_all_js_urls(domain, vt_api_key=None):

    import concurrent.futures as cf
    from urllib.parse import urljoin

    def _wayback():
        log_info(f"Querying Wayback CDX for: {domain}")
        try:
            cdx = (
                "http://web.archive.org/cdx/search/cdx"
                "?url={domain}/*"
                "&output=json"
                "&fl=original"
                "&collapse=urlkey"
                "&filter=statuscode:200"
                "&filter=mimetype:application/javascript"
            ).format(domain=domain)
            r = requests.get(cdx, headers=get_headers(), timeout=30)
            r.raise_for_status()
            data = r.json()
            return [row[0] for row in data[1:] if row[0].endswith(".js")]
        except Exception as e:
            log_error(f"Wayback CDX failure: {e}")
            return []

    def _virustotal():
        if not vt_api_key:
            return []
        log_info(f"Querying VirusTotal for: {domain}")
        try:
            url = "https://www.virustotal.com/vtapi/v2/domain/report"
            params = {"apikey": vt_api_key, "domain": domain}
            r = requests.get(url, headers=get_headers(), params=params, timeout=30)
            r.raise_for_status()
            js_urls = []
            for url_info in r.json().get("urls", []):
                u = url_info.get("url")
                if u and u.endswith(".js"):
                    js_urls.append(u)
            return js_urls
        except Exception as e:
            log_error(f"VirusTotal failure: {e}")
            return []

    # parallel fetch
    with cf.ThreadPoolExecutor(max_workers=2) as ex:
        futures = [ex.submit(_wayback)]
        if vt_api_key:
            futures.append(ex.submit(_virustotal))

        results = []
        for f in cf.as_completed(futures):
            results.extend(f.result())

    unique = sorted(set(results))
    log_success(f"Aggregated {len(unique)} unique JS URLs from Wayback + VirusTotal")
    return unique

def download_file(url, folder="bundles", proxies=None, verify_ssl=True):
    """Download a file from URL with enhanced filename handling"""
    os.makedirs(folder, exist_ok=True)
    
    # Parse URL to get filename
    parsed_url = urlparse(url)
    base_filename = os.path.basename(parsed_url.path)
    
    # Handle cases where filename is empty or doesn't end with .js
    if not base_filename or not base_filename.endswith('.js'):
        # Create a more descriptive filename for wayback/external URLs
        domain = parsed_url.netloc.replace('.', '_').replace(':', '_')
        url_hash = abs(hash(url)) % 10000
        base_filename = f"{domain}_{url_hash}.js"
    
    filename = os.path.join(folder, base_filename)
    
    # Handle filename conflicts by adding a counter
    counter = 1
    original_filename = filename
    while os.path.exists(filename):
        name_parts = original_filename.rsplit('.', 1)
        filename = f"{name_parts[0]}_{counter}.{name_parts[1]}"
        counter += 1
    
    try:
        response = requests.get(url, headers=get_headers(), proxies=proxies, verify=verify_ssl, timeout=30)
        if response.status_code == 200:
            # Check if the response content is actually JavaScript
            content = response.content
            if len(content) > 0:
                with open(filename, "wb") as f:
                    f.write(content)
                log_debug(f"Downloaded {url} -> {filename}")
                return filename
            else:
                log_warning(f"Empty content for {url}")
        else:
            log_warning(f"HTTP {response.status_code} for {url}")
    except requests.exceptions.SSLError as e:
        log_error(f"SSL Error downloading {url}: {e}. Consider using --no-verify-ssl (use with caution).")
    except requests.exceptions.Timeout:
        log_error(f"Timeout downloading {url}")
    except Exception as e:
        log_error(f"Error downloading {url}: {e}")
    return None

def try_download_map(js_url, proxies=None, verify_ssl=True):
    """Try to download source map for JS file"""
    map_url = js_url + ".map"
    try:
        response = requests.get(map_url, headers=get_headers(), proxies=proxies, verify=verify_ssl, timeout=15)
        if response.status_code == 200:
            log_success(f"Found source map: {map_url}")
            return response.json()
    except requests.exceptions.SSLError as e:
        log_error(f"SSL Error downloading map {map_url}: {e}. Consider using --no-verify-ssl (use with caution).")
    except Exception as e:
        log_error(f"Error downloading map: {e}")
    return None

def extract_sources_from_map(source_map, output_folder="output", filter_folder=None):
    """Extract source files from source map"""
    sources = source_map.get("sources", [])
    sources_content = source_map.get("sourcesContent", [])
    os.makedirs(output_folder, exist_ok=True)

    total = len(sources)
    saved = 0

    for path, content in tqdm(zip(sources, sources_content), total=total, desc="Extracting JS", colour='green'):
        if not content:
            continue
        filename = re.sub(r'^(\.\./)+', '', path)
        if filter_folder and not filename.startswith(filter_folder):
            continue
        save_path = os.path.join(output_folder, filename)
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        try:
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(content)
            saved += 1
        except Exception as e:
            log_error(f"Failed to save {filename}: {e}")
    
    log_success(f"Extracted {saved} file(s) into '{output_folder}/'")

def run_retire_js_scan(js_file_path):
    """Run retire.js vulnerability scan on a JavaScript file"""
    try:
        # Try to run retire.js if available
        result = subprocess.run(
            ['retire', '--js', js_file_path, '--outputformat', 'json'],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            try:
                vulnerabilities = json.loads(result.stdout)
                return vulnerabilities
            except json.JSONDecodeError:
                log_debug(f"Failed to parse retire.js output for {js_file_path}")
                return []
        else:
            log_debug(f"retire.js scan failed for {js_file_path}: {result.stderr}")
            return []
            
    except subprocess.TimeoutExpired:
        log_warning(f"retire.js scan timed out for {js_file_path}")
        return []
    except FileNotFoundError:
        log_debug("retire.js not found. Install with: npm install -g retire")
        return []
    except Exception as e:
        log_debug(f"Error running retire.js scan: {e}")
        return []

def get_vulnerability_patterns():
    """Get comprehensive vulnerability patterns for JavaScript analysis including framework-specific ones"""
    return {
        # Core JavaScript Vulnerabilities
        "eval() Usage": {
            "pattern": r"eval\s*\(",
            "severity": "high",
            "category": "code_injection",
            "description": "Use of eval() can lead to code injection vulnerabilities",
            "color": "bold cyan on red"
        },
        "innerHTML Assignment": {
            "pattern": r"\.innerHTML\s*=",
            "severity": "medium", 
            "category": "xss",
            "description": "Direct innerHTML assignment can lead to XSS attacks",
            "color": "black on yellow"
        },
        "document.write() Usage": {
            "pattern": r"document\.write\s*\(",
            "severity": "medium",
            "category": "xss", 
            "description": "document.write() can be exploited for XSS attacks",
            "color": "bold white on blue"
        },
        "Unsafe jQuery": {
            "pattern": r"\$\([^)]*\)\.html\s*\(",
            "severity": "medium",
            "category": "xss",
            "description": "jQuery .html() with user input can lead to XSS",
            "color": "yellow on red"
        },
        
        # React-specific Vulnerabilities
        "React dangerouslySetInnerHTML": {
            "pattern": r"dangerouslySetInnerHTML\s*=\s*\{\{?\s*__html\s*:",
            "severity": "high",
            "category": "react_xss",
            "description": "React dangerouslySetInnerHTML without sanitization",
            "color": "bold green on red"
        },
        "React href JavaScript": {
            "pattern": r"href\s*=\s*['\"]javascript:",
            "severity": "medium",
            "category": "react_xss", 
            "description": "JavaScript URLs in href attributes can execute code",
            "color": "bold green on red"
        },
        "React onClick with user data": {
            "pattern": r"onClick\s*=\s*\{[^}]*\+[^}]*\}",
            "severity": "medium",
            "category": "react_injection",
            "description": "onClick handlers with concatenated user data",
            "color": "bold yellow on magenta"
        },
        "React JSX Injection": {
            "pattern": r"<[^>]*\{\s*[^}]*\+[^}]*\}[^>]*>",
            "severity": "high",
            "category": "react_injection",
            "description": "JSX attribute with user input concatenation",
            "color": "bold yellow on magenta"
        },
        "React createRef Vulnerability": {
            "pattern": r"createRef\s*\(\s*\).*\.current\s*=.*\+",
            "severity": "medium",
            "category": "react_injection",
            "description": "React ref manipulation with user input",
            "color": "bold yellow on magenta"
        },
        "React setState with user input": {
            "pattern": r"setState\s*\(\s*\{[^}]*:\s*[^}]*\+[^}]*\}",
            "severity": "medium",
            "category": "react_injection",
            "description": "setState with concatenated user input",
            "color": "bold yellow on magenta"
        },
        "React Props Validation Bypass": {
            "pattern": r"propTypes\s*=\s*\{\s*\}",
            "severity": "low",
            "category": "react_validation",
            "description": "Empty propTypes allows any props",
            "color": "yellow"
        },
        "React Router XSS": {
            "pattern": r"<Route[^>]*component\s*=\s*\{[^}]*\+[^}]*\}",
            "severity": "high",
            "category": "react_xss",
            "description": "React Router component with user input",
            "color": "bold green on red"
        },
        
        # Vue.js Vulnerabilities  
        "Vue v-html": {
            "pattern": r"v-html\s*=",
            "severity": "high",
            "category": "vue_xss",
            "description": "Vue v-html directive can lead to XSS if not sanitized",
            "color": "bold red"
        },
        "Vue template injection": {
            "pattern": r"\{\{.*?\+.*?\}\}",
            "severity": "medium", 
            "category": "vue_injection",
            "description": "Vue template with user input concatenation",
            "color": "yellow"
        },
        "Vue v-on with user input": {
            "pattern": r"v-on:[^=]*=\s*['\"].*\+.*['\"]",
            "severity": "high",
            "category": "vue_injection",
            "description": "Vue event handler with user input concatenation",
            "color": "bold red"
        },
        "Vue render function XSS": {
            "pattern": r"render\s*:\s*function.*createElement\s*\([^)]*\+[^)]*\)",
            "severity": "high",
            "category": "vue_xss",
            "description": "Vue render function with user input",
            "color": "bold red"
        },
        "Vue directive unsafe usage": {
            "pattern": r"v-[^=]*=\s*['\"].*\$\{[^}]*\+[^}]*\}.*['\"]",
            "severity": "medium",
            "category": "vue_injection",
            "description": "Vue directive with template literal injection",
            "color": "yellow"
        },
        "Vue component props injection": {
            "pattern": r"props\s*:\s*\{[^}]*:\s*\{[^}]*type\s*:\s*Object[^}]*\}",
            "severity": "low",
            "category": "vue_validation",
            "description": "Vue component accepts any object as prop",
            "color": "white"
        },
        "Vue computed property XSS": {
            "pattern": r"computed\s*:\s*\{[^}]*:\s*function[^}]*\+[^}]*\}",
            "severity": "medium",
            "category": "vue_xss",
            "description": "Vue computed property with user input concatenation",
            "color": "bold red on yellow"
        },
        "Vue Router dynamic route": {
            "pattern": r"path\s*:\s*['\"].*\+.*['\"]",
            "severity": "medium",
            "category": "vue_injection",
            "description": "Vue Router dynamic path with user input",
            "color": "yellow"
        },
        
        # Angular Vulnerabilities
        "Angular innerHTML binding": {
            "pattern": r"\[innerHTML\]\s*=",
            "severity": "high",
            "category": "angular_xss",
            "description": "Angular innerHTML binding without sanitization",
            "color": "bold red on yellow"
        },
        "Angular bypassSecurityTrust": {
            "pattern": r"bypassSecurityTrust",
            "severity": "critical",
            "category": "angular_security",
            "description": "Angular security bypass methods are dangerous",
            "color": "bold red"
        },
        "Angular template injection": {
            "pattern": r"\{\{[^}]*\+[^}]*\}\}",
            "severity": "medium",
            "category": "angular_injection",
            "description": "Angular template with user input concatenation",
            "color": "yellow"
        },
        "Angular dynamic component": {
            "pattern": r"createComponent\s*\([^)]*\+[^)]*\)",
            "severity": "high",
            "category": "angular_injection",
            "description": "Angular dynamic component creation with user input",
            "color": "bold red"
        },
        "Angular HTTP without sanitization": {
            "pattern": r"http\.(get|post|put|delete)\s*\([^)]*\+[^)]*\)",
            "severity": "medium",
            "category": "angular_injection",
            "description": "Angular HTTP request with user input concatenation",
            "color": "megenta on white"
        },
        "Angular router outlet": {
            "pattern": r"<router-outlet[^>]*\+[^>]*>",
            "severity": "high",
            "category": "angular_injection",
            "description": "Angular router outlet with user input",
            "color": "bold red"
        },
        "Angular pipe unsafe usage": {
            "pattern": r"\|\s*[^|\s]*\s*:\s*[^|\s]*\+[^|\s]*",
            "severity": "medium",
            "category": "angular_injection",
            "description": "Angular pipe with user input concatenation",
            "color": "yellow"
        },
        "Angular directive host binding": {
            "pattern": r"@HostBinding\s*\([^)]*\+[^)]*\)",
            "severity": "medium",
            "category": "angular_injection",
            "description": "Angular host binding with user input",
            "color": "yellow"
        },
        "Angular content projection": {
            "pattern": r"<ng-content[^>]*\+[^>]*>",
            "severity": "medium",
            "category": "angular_injection",
            "description": "Angular content projection with user input",
            "color": "yellow"
        },
        # Node.js Specific Vulnerabilities
        "Node.js Path Traversal": {
            "pattern": r"(fs\.readFile|fs\.writeFile|fs\.createReadStream)\s*\([^)]*\.\.[^)]*\)",
            "severity": "high",
            "category": "node_traversal",
            "description": "File system operations with path traversal",
            "color": "bold red"
        },
        "Node.js Command Injection": {
            "pattern": r"(exec|spawn|execSync|spawnSync)\s*\([^)]*\+[^)]*\)",
            "severity": "critical",
            "category": "node_injection", 
            "description": "Command execution with user input concatenation",
            "color": "bold cyan on red"
        },
        "Node.js SQL Injection": {
            "pattern": r"(query|execute)\s*\(\s*['\"][^'\"]*\+",
            "severity": "critical",
            "category": "node_sqli",
            "description": "SQL query with string concatenation",
            "color": "bold white on magenta"
        },
        "Node.js Process Manipulation": {
            "pattern": r"process\.(env|argv|stdin|stdout)\s*\[[^]]*\+[^]]*\]",
            "severity": "high",
            "category": "node_injection",
            "description": "Process object manipulation with user input",
            "color": "bold red"
        },
        "Node.js Dynamic Require": {
            "pattern": r"require\s*\([^)]*\+[^)]*\)",
            "severity": "critical",
            "category": "node_injection",
            "description": "Dynamic require with user input can lead to code injection",
            "color": "bold cyan on red"
        },
        "Node.js Unsafe Deserialization": {
            "pattern": r"(JSON\.parse|eval|Function)\s*\([^)]*req\.(body|query|params)[^)]*\)",
            "severity": "critical",
            "category": "node_deserial",
            "description": "Unsafe deserialization of user input",
            "color": "bold cyan on red"
        },
        "Node.js Stream Injection": {
            "pattern": r"(createReadStream|createWriteStream|pipe)\s*\([^)]*\+[^)]*\)",
            "severity": "high",
            "category": "node_injection",
            "description": "Stream operations with user input concatenation",
            "color": "bold red"
        },
        "Node.js Child Process Shell": {
            "pattern": r"(spawn|exec|execFile)\s*\([^)]*shell\s*:\s*true[^)]*\)",
            "severity": "high",
            "category": "node_injection",
            "description": "Child process with shell option enabled",
            "color": "bold red"
        },
        "Node.js Express Route Injection": {
            "pattern": r"(app|router)\.(get|post|put|delete)\s*\([^)]*\+[^)]*\)",
            "severity": "medium",
            "category": "node_injection",
            "description": "Express route with user input concatenation",
            "color": "yellow"
        },
        "Node.js Module Resolution": {
            "pattern": r"(Module\._load|Module\.require)\s*\([^)]*\+[^)]*\)",
            "severity": "critical",
            "category": "node_injection",
            "description": "Module resolution with user input",
            "color": "bold cyan on red"
        },
        "Node.js Buffer Overflow": {
            "pattern": r"Buffer\.(alloc|from|allocUnsafe)\s*\([^)]*\+[^)]*\)",
            "severity": "high",
            "category": "node_buffer",
            "description": "Buffer creation with user input size",
            "color": "bold red"
        },
        "Node.js EventEmitter Injection": {
            "pattern": r"(emit|on|addListener)\s*\([^)]*\+[^)]*\)",
            "severity": "medium",
            "category": "node_injection",
            "description": "EventEmitter with user input event names",
            "color": "yellow"
        },
        
        # General Security Issues
        "Hardcoded Credentials": {
            "pattern": r"(password|pwd|pass|secret|key|token)\s*[:=]\s*['\"][^'\"]{8,}['\"]",
            "severity": "high",
            "category": "credentials",
            "description": "Hardcoded credentials found in code",
            "color": "bold red"
        },
        "Debug/Console Leftovers": {
            "pattern": r"(console\.(log|debug|info|warn|error)|debugger;)",
            "severity": "low",
            "category": "information_disclosure",
            "description": "Debug statements may leak sensitive information",
            "color": "white"
        },
        "Prototype Pollution": {
            "pattern": r"(__proto__|constructor\.prototype\.|Object\.prototype\.)",
            "severity": "medium",
            "category": "prototype_pollution",
            "description": "Potential prototype pollution vulnerability",
            "color": "yellow"
        },
        "Insecure Random": {
            "pattern": r"Math\.random\s*\(\s*\)",
            "severity": "medium",
            "category": "weak_crypto",
            "description": "Math.random() is not cryptographically secure",
            "color": "yellow"
        },
        "Insecure Cookies": {
            "pattern": r"(secure:\s*false|httpOnly:\s*false|sameSite:\s*['\"]?none['\"]?)",
            "severity": "medium",
            "category": "insecure_cookies",
            "description": "Insecure cookie configuration",
            "color": "yellow"
        },
        "CSRF Token Issues": {
            "pattern": r"(csrf|xsrf).*token.*=.*['\"]['\"]",
            "severity": "medium",
            "category": "csrf",
            "description": "Empty or missing CSRF token",
            "color": "yellow"
        }
    }

def analyze_context(content, match_start, match_end, vuln_info):
    """Enhanced context analysis with improved dead code detection and vulnerability chaining"""
    # Performance optimization: Skip intensive analysis for very large files
    if len(content) > 50000:  # Reduced to 50KB file size limit for intensive analysis
        return {
            'user_input_proximity': 0,
            'function_complexity': 1,
            'dead_code_probability': 0,
            'framework_context': 'vanilla',
            'sanitization_present': False,
            'vulnerability_chain_detected': False,
            'execution_probability': 0.5,
            'function_depth': 1,
            'conditional_execution': False
        }
    
    lines = content.split('\n')
    total_lines = len(lines)
    
    # Find the line number of the match
    char_count = 0
    line_num = 0
    for i, line in enumerate(lines):
        if char_count + len(line) >= match_start:
            line_num = i
            break
        char_count += len(line) + 1  # +1 for newline
    
    # Reduced context analysis - smaller window for better performance
    context_start = max(0, line_num - 3)  # Reduced from 10 to 3
    context_end = min(total_lines, line_num + 4)  # Reduced from 11 to 4
    context_lines = lines[context_start:context_end]
    context = '\n'.join(context_lines)
    
    # Enhanced risk factors analysis
    risk_factors = {
        'user_input_proximity': 0,
        'function_complexity': 0,
        'dead_code_probability': 0,
        'framework_context': '',
        'sanitization_present': False,
        'vulnerability_chain_detected': False,
        'execution_probability': 0.0,
        'function_depth': 0,
        'conditional_execution': False
    }
    
    # Simplified user input detection using string matching instead of regex
    user_input_keywords = ['req.', 'request.', 'process.argv', 'process.env', 'location.', 'window.', 'document.', 'params', 'body', 'query']
    
    context_lower = context.lower()
    user_input_count = 0
    for keyword in user_input_keywords:
        if keyword in context_lower:
            user_input_count += 1
    
    risk_factors['user_input_proximity'] = min(user_input_count / 5.0, 1.0)  # Normalize to 0-1
    
    # Simplified function complexity analysis (performance optimized)
    function_indicators = {
        'nesting_levels': min(context.count('{') - context.count('}'), 10),  # Cap at reasonable level
        'conditions': min(context.count('if') + context.count('else') + context.count('switch'), 20),
        'loops': min(context.count('for') + context.count('while'), 10),
        'function_calls': min(context.count('('), 50)  # Simple count instead of regex
    }
    
    complexity_score = (
        function_indicators['nesting_levels'] * 0.4 +
        function_indicators['conditions'] * 0.3 +
        function_indicators['loops'] * 0.2 +
        function_indicators['function_calls'] * 0.01
    )
    
    risk_factors['function_complexity'] = min(complexity_score / 10, 1.0)  # Normalize to 0-1
    
    # Simplified dead code detection (performance optimized)
    dead_code_score = 0
    if 'test' in context.lower() or 'mock' in context.lower() or 'spec' in context.lower():
        dead_code_score += 0.7
    if 'console.log' in context or 'debugger' in context:
        dead_code_score += 0.2
    if 'TODO' in context or 'FIXME' in context:
        dead_code_score += 0.1
    
    risk_factors['dead_code_probability'] = min(dead_code_score, 1.0)
    
    # Simplified framework context detection (performance optimized)
    detected_frameworks = []
    context_lower = context.lower()
    
    # Simple string-based detection instead of complex regex
    if 'react' in context_lower or 'usestate' in context_lower or 'jsx' in context_lower:
        detected_frameworks.append('react')
    if 'vue' in context_lower or 'v-for' in context_lower or 'v-if' in context_lower:
        detected_frameworks.append('vue')
    if '@angular' in context_lower or '@component' in context_lower:
        detected_frameworks.append('angular')
    if 'require(' in context or 'module.exports' in context:
        detected_frameworks.append('nodejs')
    if 'express' in context_lower and 'app.' in context:
        detected_frameworks.append('node_express')
    if '$(' in context or 'jquery' in context_lower:
        detected_frameworks.append('jquery')
    
    risk_factors['framework_context'] = ','.join(detected_frameworks) if detected_frameworks else 'vanilla'
    
    # Simplified sanitization detection (performance optimized)
    sanitization_keywords = ['sanitize', 'escape', 'encode', 'dompurify', 'encodeuri', 'csrf', 'xsrf', 'token', 'helmet', 'cors']
    for keyword in sanitization_keywords:
        if keyword in context_lower:
            risk_factors['sanitization_present'] = True
            break
    
    # Simplified vulnerability chain detection (performance optimized)
    if user_input_count > 0:
        dangerous_sinks = ['eval(', 'function(', 'settimeout(', 'innerhtml', 'document.write', 'exec(', 'spawn(']
        for sink in dangerous_sinks:
            if sink in context_lower:
                risk_factors['vulnerability_chain_detected'] = True
                break
    
    # Simplified execution probability analysis (performance optimized)
    execution_score = 0.5  # Default moderate probability
    
    if 'function' not in context_lower and 'class' not in context_lower:
        execution_score += 0.3  # In main flow
    if 'if' in context or 'switch' in context:
        execution_score -= 0.1  # Conditional execution reduces probability
    if 'addeventlistener' in context_lower or 'onclick' in context_lower:
        execution_score += 0.2  # Event handlers likely to execute
    if 'app.get' in context_lower or 'app.post' in context_lower:
        execution_score += 0.3  # API endpoints likely to execute
    
    risk_factors['execution_probability'] = min(execution_score, 1.0)
    risk_factors['conditional_execution'] = 'if' in context or 'switch' in context
    
    # Function depth analysis
    function_depth = context.count('function') + context.count('=>') + context.count('class')
    risk_factors['function_depth'] = min(function_depth / 3, 1.0)
    
    return risk_factors

def calculate_risk_score(vuln_info, context_analysis):
    """Enhanced CVSS-like risk scoring with comprehensive context analysis"""
    base_scores = {
        'critical': 9.0, 'high': 7.0, 'medium': 4.0, 'low': 2.0, 'info': 1.0
    }
    
    base_score = base_scores.get(vuln_info.get('severity', 'medium'), 4.0)
    
    # CVSS-like factors: Exploitability × Impact × Exposure
    exploitability = 1.0
    impact = 1.0
    exposure = 1.0
    
    # Exploitability factors
    if context_analysis['user_input_proximity'] > 0:
        exploitability += 0.3 * min(context_analysis['user_input_proximity'], 3)
    
    if context_analysis['vulnerability_chain_detected']:
        exploitability += 0.5  # Vulnerability chaining significantly increases exploitability
    
    if context_analysis['sanitization_present']:
        exploitability -= 0.4  # Sanitization makes exploitation harder
    
    # Execution probability affects exploitability
    exploitability *= (0.5 + context_analysis['execution_probability'] * 0.5)
    
    # Impact factors
    framework_impact_multipliers = {
        'react': 0.3, 'vue': 0.3, 'angular': 0.3,  # Client-side frameworks
        'node_express': 0.5, 'nodejs': 0.5,        # Server-side - higher impact
        'jquery': 0.2, 'lodash': 0.1, 'vanilla': 0.1
    }
    
    frameworks = context_analysis['framework_context'].split(',')
    for framework in frameworks:
        if framework in framework_impact_multipliers:
            impact += framework_impact_multipliers[framework]
    
    # Function complexity increases potential impact
    impact += context_analysis['function_complexity'] * 0.2
    
    # Function depth increases impact (deeper functions may have more privileges)
    impact += context_analysis['function_depth'] * 0.1
    
    # Exposure factors
    exposure = 1.0
    
    # Dead code reduces exposure
    exposure -= context_analysis['dead_code_probability'] * 0.6
    
    # Conditional execution reduces exposure
    if context_analysis['conditional_execution']:
        exposure *= 0.7
    
    # Calculate final risk score
    risk_multiplier = exploitability * impact * exposure
    
    # Apply category-specific adjustments
    category_multipliers = {
        'injection': 1.3,      # SQL injection, command injection
        'xss': 1.2,           # Cross-site scripting
        'crypto': 1.1,        # Cryptographic issues
        'auth': 1.4,          # Authentication bypass
        'path_traversal': 1.2, # Path traversal
        'prototype': 1.1,     # Prototype pollution
        'dependency': 1.0,    # Dependency vulnerabilities
        'info_disclosure': 0.9 # Information disclosure
    }
    
    category = vuln_info.get('category', 'general')
    if category in category_multipliers:
        risk_multiplier *= category_multipliers[category]
    
    # Security controls adjustment
    if 'security' in context_analysis['framework_context']:
        risk_multiplier *= 0.8  # Security-focused frameworks/libraries
    
    final_score = min(10.0, max(1.0, base_score * risk_multiplier))
    
    # Additional scoring details for reporting
    scoring_details = {
        'base_score': base_score,
        'exploitability': round(exploitability, 2),
        'impact': round(impact, 2),
        'exposure': round(exposure, 2),
        'risk_multiplier': round(risk_multiplier, 2),
        'final_score': round(final_score, 1)
    }
    
    return round(final_score, 1), scoring_details

def scan_js_vulnerabilities(file_path):
    """Enhanced vulnerability scanning with context analysis and risk scoring"""
    vulnerabilities = []
    
    # Performance optimization: Skip only very specific problematic files that were causing CPU spikes
    file_path_lower = file_path.lower()
    
    # Only skip the most problematic files that caused hangs - be very selective
    skip_files = [
        'assert.js',           # This specific file caused CPU spikes
        'miniCreateReactContext.js'  # This specific file caused CPU spikes
    ]
    
    # Check only for specific problematic filenames (very targeted)
    filename = file_path_lower.split('/')[-1]  # Get just the filename
    for skip_file in skip_files:
        if filename == skip_file.lower():
            log_debug(f"Skipping problematic file: {file_path}")
            return vulnerabilities
    
    # Skip node_modules but allow everything else
    if '/node_modules/' in file_path_lower:
        log_debug(f"Skipping node_modules file: {file_path}")
        return vulnerabilities
    
    # Performance optimization: Skip very large files to prevent hanging
    try:
        file_size = os.path.getsize(file_path)
        if file_size > 512 * 1024:  # Skip files larger than 512KB (reduced from 1MB)
            log_debug(f"Skipping large file: {file_path} ({file_size} bytes)")
            return vulnerabilities
    except OSError:
        return vulnerabilities
    
    # Pattern-based vulnerability scanning
    vulnerability_patterns = get_vulnerability_patterns()
    
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Performance optimization: Skip files with excessive content
        if len(content) > 200000:  # Skip files with more than 200KB of content (reduced from 500KB)
            log_debug(f"Skipping large content file: {file_path} ({len(content)} chars)")
            return vulnerabilities
            
        # Limit the number of patterns to check for performance
        pattern_limit = 25  # Increased to capture more vulnerabilities while maintaining performance
        pattern_items = list(vulnerability_patterns.items())[:pattern_limit]
        
        for vuln_name, vuln_info in pattern_items:
            pattern = vuln_info['pattern']
            
            try:
                # Find all matches with their positions (limit to first 5 matches per pattern)
                match_count = 0
                for match in re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE):
                    match_count += 1
                    if match_count > 5:  # Limit matches per pattern to prevent performance issues (reduced from 10)
                        break
                        
                    match_text = match.group()
                    match_start = match.start()
                    match_end = match.end()
                    
                    # Analyze context around the vulnerability
                    context_analysis = analyze_context(content, match_start, match_end, vuln_info)
                    
                    # Calculate dynamic risk score with detailed scoring
                    risk_score, scoring_details = calculate_risk_score(vuln_info, context_analysis)
                    
                    vulnerabilities.append({
                        'type': 'pattern',
                        'name': vuln_name,
                        'severity': vuln_info['severity'],
                        'risk_score': risk_score,
                        'scoring_details': scoring_details,
                        'category': vuln_info['category'],
                        'description': vuln_info['description'],
                        'match': match_text,
                        'line_number': content[:match_start].count('\n') + 1,
                        'context_analysis': context_analysis,
                        'file': file_path
                    })
                    log_debug(f"Found vulnerability: {vuln_name} (risk: {risk_score}) in {file_path}")
            except re.error as regex_error:
                log_debug(f"Regex error for pattern {vuln_name}: {regex_error}")
                continue
            except Exception as pattern_error:
                log_debug(f"Error processing pattern {vuln_name}: {pattern_error}")
                continue
    
    except Exception as e:
        log_error(f"Error scanning {file_path}: {e}")
    
    # retire.js vulnerability scanning
    retire_vulns = run_retire_js_scan(file_path)
    for vuln in retire_vulns:
        vulnerabilities.append({
            'type': 'retire',
            'name': vuln.get('component', 'Unknown'),
            'severity': vuln.get('severity', 'unknown'),
            'risk_score': base_scores.get(vuln.get('severity', 'medium'), 4.0),
            'category': 'dependency',
            'description': f"Vulnerable dependency: {vuln.get('component', 'Unknown')}",
            'version': vuln.get('version', ''),
            'vulnerabilities': vuln.get('vulnerabilities', []),
            'file': file_path
        })
        log_debug(f"Found retire.js vulnerability: {vuln.get('component', 'Unknown')} in {file_path}")
    
    return vulnerabilities

def get_enhanced_patterns():
    """Get enhanced regex patterns for secret detection"""
    patterns = {
        "URL": r"https?://[^\s\"'`>]+",
        "IP Address": r"\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b",
        "Email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
        "AWS Access Key": r"AKIA[0-9A-Z]{16}",
        "AWS Secret Key": r"(?i)aws(.{0,20})?(secret|key)['\"=\s:]{1,10}([0-9a-zA-Z\/+]{40})",
        "API Key": r"(?i)(api[_-]?key)['\"=\s:]{1,10}[a-z0-9]{16,45}",
        "Bearer Token": r"(?i)(bearer\s+)[a-z0-9\-_\.=]{20,}",
        "JWT Token": r"eyJ[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+",
        "OAuth Token": r"(?i)(oauth[_-]?token)['\"=\s:]{1,10}[a-z0-9]{16,45}",
        "Password": r"(?i)(pass|pwd|password)['\"=\s:]{1,10}[^\s\"'`>]{4,}",
        "Secret": r'(?i)(secret|token|key|api[_-]?key|access[_-]?key)["\'\s:=]{1,10}[\'"]?([A-Za-z0-9\-_]{8,})',
        "Private Key": r"-----BEGIN [A-Z ]+PRIVATE KEY-----[\s\S]*?-----END [A-Z ]+PRIVATE KEY-----",
        "SSH Key": r"ssh-rsa [A-Za-z0-9+/]+[=]{0,2}",
        "Database URL": r"(?i)(mongodb|mysql|postgresql|sqlite)://[^\s\"'`>]+",
        "DB Password": r"(?i)(db[_-]?password|database[_-]?password)['\"=\s:]{1,10}[^\s\"'`>]{4,}",
        "DB Username": r"(?i)(db[_-]?user|database[_-]?user)['\"=\s:]{1,10}[^\s\"'`>]{3,}",
        "Connection String": r"(?i)(connection[_-]?string|conn[_-]?str)['\"=\s:]{1,10}[^\s\"'`>]{10,}",
        "GitHub Token": r"gh[pousr]_[A-Za-z0-9]{36}",
        "Slack Token": r"xox[baprs]-[A-Za-z0-9-]{10,48}",
        "Firebase Key": r"AAAA[A-Za-z0-9_-]{7}:[A-Za-z0-9_-]{140}",
        "Google API Key": r"AIza[0-9A-Za-z-_]{35}",
        "Stripe Key": r"sk_live_[0-9a-zA-Z]{24}",
        "Twilio Key": r"SK[0-9a-fA-F]{32}",
        "Comments": r"(?://.*?$|/\*[\s\S]*?\*/)",
    }
    return patterns

def generate_html_report(findings, html_output_file="report.html", include_charts=False, vulnerabilities=None, website_name=None):
    """Generate enhanced HTML report with interactive charts using Chart.js"""
    categorized_findings = {}
    for label, value, location in findings:
        # Filter out vulnerability entries to avoid duplication
        # Vulnerabilities will be shown in their own separate section
        if not label.startswith('Vulnerability:'):
            if label not in categorized_findings:
                categorized_findings[label] = []
            categorized_findings[label].append((value, location))

    # Process vulnerabilities separately if provided
    vuln_stats = {}
    vuln_timeline = {}
    if vulnerabilities:
        for vuln_label, vuln_value, vuln_location, vuln_severity in vulnerabilities:
            if vuln_severity not in vuln_stats:
                vuln_stats[vuln_severity] = 0
            vuln_stats[vuln_severity] += 1
            
            # Create timeline data based on file path patterns
            file_type = 'other'
            if '.min.js' in vuln_location:
                file_type = 'minified'
            elif '/node_modules/' in vuln_location:
                file_type = 'dependencies'
            elif any(fw in vuln_location.lower() for fw in ['react', 'vue', 'angular']):
                file_type = 'framework'
            elif '/src/' in vuln_location or '/app/' in vuln_location:
                file_type = 'source'
            
            vuln_timeline[file_type] = vuln_timeline.get(file_type, 0) + 1

    # Prepare chart data for regular findings - limit to top 10 categories for performance
    sorted_findings = sorted(categorized_findings.items(), key=lambda x: len(x[1]), reverse=True)
    top_categories = sorted_findings[:10]  # Limit to top 10 categories
    
    if len(sorted_findings) > 10:
        # Group remaining categories as "Others"
        others_count = sum(len(items) for _, items in sorted_findings[10:])
        top_categories.append(("Others", [None] * others_count))
    
    if top_categories:
        chart_data = {
            'labels': [cat[0] for cat in top_categories],
            'counts': [len(cat[1]) for cat in top_categories],
            'colors': [
                '#e74c3c', '#f39c12', '#2ecc71', '#3498db', '#9b59b6',
                '#1abc9c', '#e67e22', '#34495e', '#95a5a6', '#f1c40f',
                '#16a085', '#27ae60', '#2980b9', '#8e44ad', '#c0392b', '#7f8c8d'
            ]
        }
    else:
        # Provide default data when no findings are available
        chart_data = {
            'labels': ['No findings'],
            'counts': [1],
            'colors': ['#95a5a6']
        }

    # Prepare vulnerability chart data
    severity_colors = {
        'critical': '#c0392b',
        'high': '#e74c3c', 
        'medium': '#f39c12',
        'low': '#2ecc71',
        'info': '#3498db'
    }
    
    if vuln_stats:
        vuln_chart_data = {
            'labels': list(vuln_stats.keys()),
            'counts': list(vuln_stats.values()),
            'colors': [severity_colors.get(severity, '#95a5a6') for severity in vuln_stats.keys()]
        }
    else:
        # Provide default data when no vulnerabilities are found
        vuln_chart_data = {
            'labels': ['No vulnerabilities found'],
            'counts': [1],
            'colors': ['#2ecc71']
        }
    
    # Prepare timeline chart data
    if vuln_timeline:
        timeline_data = {
            'labels': list(vuln_timeline.keys()),
            'counts': list(vuln_timeline.values()),
            'colors': ['#3498db', '#e74c3c', '#f39c12', '#2ecc71', '#9b59b6']
        }
    else:
        # Provide default data when no timeline data is available
        timeline_data = {
            'labels': ['No file type data'],
            'counts': [1],
            'colors': ['#95a5a6']
        }

    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>FerretJS Enhanced - Security Findings Report</title>"""

    if include_charts:
        html_content += """
    <!-- Chart.js for interactive charts with fallback -->
    <script>
        // Fallback Chart.js loading with multiple CDNs
        function loadChartJS() {
            const cdnUrls = [
                'https://cdn.jsdelivr.net/npm/chart.js@4.2.1/dist/chart.umd.js',
                'https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.2.1/chart.umd.js',
                'https://unpkg.com/chart.js@4.2.1/dist/chart.umd.js'
            ];
            
            function tryLoadScript(urls, index = 0) {
                if (index >= urls.length) {
                    console.error('All Chart.js CDN attempts failed');
                    return;
                }
                
                const script = document.createElement('script');
                script.src = urls[index];
                script.onload = function() {
                    console.log('Chart.js loaded successfully from:', urls[index]);
                };
                script.onerror = function() {
                    console.warn('Failed to load Chart.js from:', urls[index]);
                    tryLoadScript(urls, index + 1);
                };
                document.head.appendChild(script);
            }
            
            tryLoadScript(cdnUrls);
        }
        
        // Load Chart.js immediately
        loadChartJS();
    </script>"""

    html_content += """
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #1a1a1a 0%, #2c2c2c 100%);
            min-height: 100vh;
            transition: all 0.3s ease;
        }
        .container {
            max-width: 1400px;
            margin: 0 auto;
            background: #1e1e1e;
            color: #e0e0e0;
            border-radius: 15px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.5);
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #2c2c2c 0%, #1a1a1a 100%);
            color: #ffffff;
            padding: 30px;
            text-align: center;
        }
        .header h1 {
            margin: 0;
            font-size: 2.5em;
            font-weight: 300;
        }
        .header p {
            margin: 10px 0 0 0;
            opacity: 0.8;
        }
        .content {
            padding: 30px;
            background: #1e1e1e;
        }
        
        /* Enhanced Dark Mode Styles */
        .dark-mode {
            background: linear-gradient(135deg, #1a1a1a 0%, #2c2c2c 100%);
        }
        .dark-mode .container {
            background: #1e1e1e;
            color: #e0e0e0;
            box-shadow: 0 20px 40px rgba(0,0,0,0.5);
        }
        .dark-mode .header {
            background: linear-gradient(135deg, #2c2c2c 0%, #1a1a1a 100%);
            color: #ffffff;
        }
        .dark-mode .content {
            background: #1e1e1e;
        }
        
        .controls {
            margin-bottom: 30px;
            text-align: center;
        }
        .btn {
            background: linear-gradient(135deg, #4a4a4a 0%, #6a6a6a 100%);
            color: #ffffff;
            border: none;
            padding: 12px 24px;
            border-radius: 25px;
            cursor: pointer;
            font-size: 16px;
            margin: 0 10px;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(0,0,0,0.4);
        }
        .btn:hover {
            background: linear-gradient(135deg, #5a5a5a 0%, #7a7a7a 100%);
            transform: translateY(-2px);
            box-shadow: 0 10px 25px rgba(0,0,0,0.6);
        }
        .btn:active {
            transform: translateY(0);
        }
        
        /* Dark mode button styles */
        .dark-mode .btn {
            background: linear-gradient(135deg, #4a4a4a 0%, #6a6a6a 100%);
            color: #ffffff;
            box-shadow: 0 4px 15px rgba(0,0,0,0.4);
        }
        .dark-mode .btn:hover {
            background: linear-gradient(135deg, #5a5a5a 0%, #7a7a7a 100%);
            box-shadow: 0 10px 25px rgba(0,0,0,0.6);
        }
        
        .stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .stat-card {
            background: #2c2c2c;
            color: #e0e0e0;
            padding: 20px;
            border-radius: 10px;
            text-align: center;
            box-shadow: 0 5px 15px rgba(0,0,0,0.3);
            transition: all 0.3s ease;
        }
        .stat-card:hover {
            background: #3c3c3c;
            transform: translateY(-5px);
            box-shadow: 0 10px 25px rgba(0,0,0,0.5);
        }
        .dark-mode .stat-card {
            background: #2c2c2c;
            color: #e0e0e0;
            box-shadow: 0 5px 15px rgba(0,0,0,0.3);
        }
        .dark-mode .stat-card:hover {
            background: #3c3c3c;
            box-shadow: 0 10px 25px rgba(0,0,0,0.5);
        }
        
        .stat-number {
            font-size: 2em;
            font-weight: bold;
            color: #8a9cff;
            margin-bottom: 10px;
        }
        .dark-mode .stat-number {
            color: #8a9cff;
        }
        
        .category-section {
            margin-bottom: 20px;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            transition: all 0.3s ease;
        }
        .category-section:hover {
            box-shadow: 0 10px 25px rgba(0,0,0,0.15);
        }
        .dark-mode .category-section {
            box-shadow: 0 5px 15px rgba(0,0,0,0.3);
        }
        .dark-mode .category-section:hover {
            box-shadow: 0 10px 25px rgba(0,0,0,0.5);
        }
        
        .category-header {
            padding: 20px;
            font-size: 1.2em;
            font-weight: bold;
            color: white;
            cursor: pointer;
            transition: all 0.3s ease;
            position: relative;
            user-select: none;
        }
        .category-header:hover {
            opacity: 0.9;
        }
        .category-header::after {
            content: '▼';
            position: absolute;
            right: 20px;
            top: 50%;
            transform: translateY(-50%);
            transition: transform 0.3s ease;
        }
        .category-header.expanded::after {
            transform: translateY(-50%) rotate(180deg);
        }
        
        .category-content {
            background: white;
            overflow: hidden;
            transition: all 0.3s ease;
            max-height: 0;
            opacity: 0;
        }
        .category-content.expanded {
            max-height: none;
            opacity: 1;
            padding: 0;
        }
        .dark-mode .category-content {
            background: #2c2c2c;
            color: #e0e0e0;
        }
        
        .findings-table {
            width: 100%;
            border-collapse: collapse;
            margin: 0;
        }
        .findings-table th,
        .findings-table td {
            padding: 16px;
            text-align: left;
            border-bottom: 1px solid #3c3c3c;
            font-size: 0.95em;
            line-height: 1.4;
        }
        .findings-table th {
            background: #1a1a1a;
            color: #e0e0e0;
            font-weight: bold;
            position: sticky;
            top: 0;
            z-index: 10;
            border-bottom: 1px solid #3c3c3c;
        }
        .dark-mode .findings-table th {
            background: #1a1a1a;
            color: #e0e0e0;
            border-bottom: 1px solid #3c3c3c;
        }
        .dark-mode .findings-table td {
            border-bottom-color: #3c3c3c;
            color: #e0e0e0;
        }
        
        .findings-table tr:hover {
            background: rgba(102, 126, 234, 0.1);
        }
        .dark-mode .findings-table tr:hover {
            background: rgba(140, 160, 255, 0.1);
        }
        
        .finding-value {
            font-family: 'Courier New', monospace;
            background: #1a1a1a;
            border-color: #3c3c3c;
            color: #e0e0e0;
            padding: 10px 14px;
            border-radius: 6px;
            word-break: break-all;
            font-size: 1em;
            line-height: 1.4;
            border: 1px solid #3c3c3c;
        }
        .dark-mode .finding-value {
            background: #1a1a1a;
            border-color: #3c3c3c;
            color: #e0e0e0;
        }
        
        .finding-location {
            font-size: 0.95em;
            color: #b0b0b0;
            word-break: break-all;
            line-height: 1.3;
        }
        .dark-mode .finding-location {
            color: #b0b0b0;
        }
        
        .no-findings {
            padding: 40px;
            text-align: center;
            color: #b0b0b0;
            font-style: italic;
        }
        
        .vulnerability-type {
            background: rgba(255, 107, 107, 0.1);
            color: #ff6b6b;
            padding: 4px 8px;
            border-radius: 4px;
            font-weight: bold;
            font-size: 0.9em;
            border: 1px solid rgba(255, 107, 107, 0.3);
        }
        .dark-mode .no-findings {
            color: #b0b0b0;
        }
        
        /* Category-specific colors */
        .category-password { background: linear-gradient(135deg, #e74c3c, #c0392b); }
        .category-secret { background: linear-gradient(135deg, #e67e22, #d35400); }
        .category-private-key { background: linear-gradient(135deg, #e74c3c, #c0392b); }
        .category-api-key { background: linear-gradient(135deg, #f39c12, #e67e22); }
        .category-aws-access-key { background: linear-gradient(135deg, #f39c12, #e67e22); }
        .category-aws-secret-key { background: linear-gradient(135deg, #e74c3c, #c0392b); }
        .category-jwt-token { background: linear-gradient(135deg, #9b59b6, #8e44ad); }
        .category-bearer-token { background: linear-gradient(135deg, #9b59b6, #8e44ad); }
        .category-oauth-token { background: linear-gradient(135deg, #9b59b6, #8e44ad); }
        .category-database-url { background: linear-gradient(135deg, #e74c3c, #c0392b); }
        .category-db-password { background: linear-gradient(135deg, #e74c3c, #c0392b); }
        .category-db-username { background: linear-gradient(135deg, #f39c12, #e67e22); }
        .category-connection-string { background: linear-gradient(135deg, #e74c3c, #c0392b); }
        .category-url { background: linear-gradient(135deg, #3498db, #2980b9); }
        .category-ip-address { background: linear-gradient(135deg, #1abc9c, #16a085); }
        .category-email { background: linear-gradient(135deg, #2ecc71, #27ae60); }
        .category-comments { background: linear-gradient(135deg, #95a5a6, #7f8c8d); }
        .category-github-token { background: linear-gradient(135deg, #f39c12, #e67e22); }
        .category-slack-token { background: linear-gradient(135deg, #f39c12, #e67e22); }
        .category-firebase-key { background: linear-gradient(135deg, #f39c12, #e67e22); }
        .category-google-api-key { background: linear-gradient(135deg, #f39c12, #e67e22); }
        .category-stripe-key { background: linear-gradient(135deg, #e74c3c, #c0392b); }
        .category-twilio-key { background: linear-gradient(135deg, #f39c12, #e67e22); }
        
        /* Dark mode category colors - darker variants */
        .dark-mode .category-password { background: linear-gradient(135deg, #c0392b, #a93226); }
        .dark-mode .category-secret { background: linear-gradient(135deg, #d35400, #ba4a00); }
        .dark-mode .category-private-key { background: linear-gradient(135deg, #c0392b, #a93226); }
        .dark-mode .category-api-key { background: linear-gradient(135deg, #e67e22, #d68910); }
        .dark-mode .category-aws-access-key { background: linear-gradient(135deg, #e67e22, #d68910); }
        .dark-mode .category-aws-secret-key { background: linear-gradient(135deg, #c0392b, #a93226); }
        .dark-mode .category-jwt-token { background: linear-gradient(135deg, #8e44ad, #7d3c98); }
        .dark-mode .category-bearer-token { background: linear-gradient(135deg, #8e44ad, #7d3c98); }
        .dark-mode .category-oauth-token { background: linear-gradient(135deg, #8e44ad, #7d3c98); }
        .dark-mode .category-database-url { background: linear-gradient(135deg, #c0392b, #a93226); }
        .dark-mode .category-db-password { background: linear-gradient(135deg, #c0392b, #a93226); }
        .dark-mode .category-db-username { background: linear-gradient(135deg, #e67e22, #d68910); }
        .dark-mode .category-connection-string { background: linear-gradient(135deg, #c0392b, #a93226); }
        .dark-mode .category-url { background: linear-gradient(135deg, #2980b9, #2471a3); }
        .dark-mode .category-ip-address { background: linear-gradient(135deg, #16a085, #138d75); }
        .dark-mode .category-email { background: linear-gradient(135deg, #27ae60, #239b56); }
        .dark-mode .category-comments { background: linear-gradient(135deg, #7f8c8d, #707b7c); }
        .dark-mode .category-github-token { background: linear-gradient(135deg, #e67e22, #d68910); }
        .dark-mode .category-slack-token { background: linear-gradient(135deg, #e67e22, #d68910); }
        .dark-mode .category-firebase-key { background: linear-gradient(135deg, #e67e22, #d68910); }
        .dark-mode .category-google-api-key { background: linear-gradient(135deg, #e67e22, #d68910); }
        .dark-mode .category-stripe-key { background: linear-gradient(135deg, #c0392b, #a93226); }
        .dark-mode .category-twilio-key { background: linear-gradient(135deg, #e67e22, #d68910); }
        
        /* Chart styles */
        .charts-section {
            margin: 30px 0;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 10px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }
        .dark-mode .charts-section {
            background: #2c2c2c;
        }
        .chart-container {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
            margin-top: 20px;
        }
        .chart-item {
            background: #1e1e1e;
            color: #e0e0e0;
            padding: 20px;
            border-radius: 10px;
            text-align: center;
            box-shadow: 0 5px 15px rgba(0,0,0,0.3);
        }
        .dark-mode .chart-item {
            background: #1e1e1e;
            color: #e0e0e0;
        }
        .chart-item h3 {
            margin: 15px 0 0 0;
            color: #e0e0e0;
        }
        .dark-mode .chart-item h3 {
            color: #e0e0e0;
        }
        .chart-item {
            height: 350px;
            position: relative;
        }
        .chart-item canvas {
            max-width: 100%;
            height: 300px !important;
            max-height: 300px !important;
        }
        .chart-loading {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            height: 300px;
            color: #666;
        }
        .dark-mode .chart-loading {
            color: #b0b0b0;
        }
        .spinner {
            width: 40px;
            height: 40px;
            border: 4px solid #f3f3f3;
            border-top: 4px solid #667eea;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin-bottom: 15px;
        }
        .dark-mode .spinner {
            border-color: #444;
            border-top-color: #8a9cff;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        /* CSS-only chart styles */
        .css-bar-chart {
            width: 100%;
            max-width: 100%;
            height: 300px;
            overflow-y: auto;
            padding: 10px;
        }
        .bar-item {
            margin-bottom: 15px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .bar-label {
            width: 120px;
            text-align: right;
            font-size: 12px;
            font-weight: bold;
            color: #333;
            flex-shrink: 0;
        }
        .dark-mode .bar-label {
            color: #e0e0e0;
        }
        .bar-container {
            flex: 1;
            position: relative;
            height: 25px;
            background: #f0f0f0;
            border-radius: 12px;
            overflow: hidden;
        }
        .dark-mode .bar-container {
            background: #444;
        }
        .bar-fill {
            height: 100%;
            border-radius: 12px;
            transition: width 0.8s ease;
            display: flex;
            align-items: center;
            justify-content: flex-end;
            padding-right: 8px;
            color: white;
            font-weight: bold;
            font-size: 12px;
        }
        .bar-value {
            position: absolute;
            right: 8px;
            top: 50%;
            transform: translateY(-50%);
            color: white;
            font-weight: bold;
            font-size: 12px;
            text-shadow: 1px 1px 2px rgba(0,0,0,0.5);
        }
        
        .css-pie-chart {
            width: 100%;
            height: 300px;
            display: flex;
            gap: 20px;
            align-items: center;
            justify-content: center;
        }
        .pie-container {
            width: 150px;
            height: 150px;
            position: relative;
            border-radius: 50%;
            overflow: hidden;
            box-shadow: 0 5px 15px rgba(0,0,0,0.2);
        }
        .pie-legend {
            flex: 1;
            max-height: 150px;
            overflow-y: auto;
            padding: 10px;
        }
        .legend-item {
            display: flex;
            align-items: center;
            margin-bottom: 8px;
            font-size: 12px;
        }
        .legend-color {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 8px;
            flex-shrink: 0;
        }
        .legend-text {
            color: #333;
            font-weight: 500;
        }
        .dark-mode .legend-text {
            color: #e0e0e0;
        }
        
        /* Responsive design */
        @media (max-width: 768px) {
            .container {
                margin: 10px;
                border-radius: 10px;
            }
            .content {
                padding: 20px;
            }
            .btn {
                display: block;
                margin: 10px auto;
            }
            .stats {
                grid-template-columns: 1fr;
            }
            .findings-table th,
            .findings-table td {
                padding: 10px;
                font-size: 0.9em;
            }
            .chart-container {
                grid-template-columns: 1fr;
                gap: 20px;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔍 FerretJS Enhanced</h1>
            <p>JavaScript Security Findings Report</p>
        </div>
        <div class="content">
            <div class="controls">
                <button class="btn" onclick="expandAll()">📂 Expand All</button>
                <button class="btn" onclick="collapseAll()">📁 Collapse All</button>
                <button class="btn" onclick="exportFindings()">💾 Export Data</button>
            </div>
"""

    # Add statistics
    total_findings = len(findings)
    unique_categories = len(categorized_findings)
    
    html_content += f"""
            <div class="stats">
                <div class="stat-card">
                    <div class="stat-number">{total_findings}</div>
                    <div>Total Findings</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">{unique_categories}</div>
                    <div>Categories</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">{len(set(f[2] for f in findings))}</div>
                    <div>Files Analyzed</div>
                </div>
            </div>
"""

    # Add charts section if visualization is enabled
    if include_charts and (categorized_findings or vuln_stats):
        html_content += """
            <div class="charts-section">
                <h2 style="text-align: center; margin-bottom: 30px; color: #039cdf;">📊 Security Analysis Dashboard</h2>
                <div class="chart-container">"""
        
        # Add only the two specific charts requested
        
        # 1. Pattern Category Comparison chart (if pattern findings exist)
        if categorized_findings:
            html_content += """
                    <div class="chart-item">
                        <div class="chart-loading" style="display: none;"></div>
                        <canvas id="barChart" width="400" height="400"></canvas>
                        <h3>📈 Pattern Category Comparison</h3>
                    </div>"""
        
        # 2. Vulnerability Count by Severity chart (if vulnerabilities exist)
        if vuln_stats:
            html_content += """
                    <div class="chart-item">
                        <div class="chart-loading" style="display: none;"></div>
                        <canvas id="vulnBarChart" width="400" height="400"></canvas>
                        <h3>🔍 Vulnerability Count by Severity</h3>
                    </div>"""
        
        html_content += """
                </div>
            </div>
"""

    # Add categorized findings
    for category, items in categorized_findings.items():
        css_class = f"category-{category.lower().replace(' ', '-').replace('_', '-')}"
        safe_id = category.replace(' ', '_').replace('-', '_')
        html_content += f"""
            <div class="category-section">
                <div class="category-header {css_class}" onclick="toggleCategory('{safe_id}')">
                    {category} ({len(items)} findings)
                </div>
                <div class="category-content" id="{safe_id}">
"""
        if items:
            html_content += """
                    <table class="findings-table">
                        <thead>
                            <tr>
                                <th style="width: 50%;">Value</th>
                                <th style="width: 50%;">Location</th>
                            </tr>
                        </thead>
                        <tbody>
"""
            for value, location in items:
                # Escape HTML characters
                escaped_value = value.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
                escaped_location = location.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
                html_content += f"""
                            <tr>
                                <td><span class="finding-value">{escaped_value}</span></td>
                                <td><span class="finding-location">{escaped_location}</span></td>
                            </tr>
"""
            html_content += """
                        </tbody>
                    </table>
"""
        else:
            html_content += '<div class="no-findings">No findings for this category.</div>'
        
        html_content += """
                </div>
            </div>
"""

    # Add vulnerabilities section if vulnerabilities exist
    if vulnerabilities:
        # Group vulnerabilities by severity and type
        vuln_by_severity = {}
        for vuln_label, vuln_value, vuln_location, vuln_severity in vulnerabilities:
            if vuln_severity not in vuln_by_severity:
                vuln_by_severity[vuln_severity] = []
            vuln_by_severity[vuln_severity].append((vuln_label, vuln_value, vuln_location))
        
        # Sort severities by priority (critical first)
        severity_order = ['critical', 'high', 'medium', 'low', 'info']
        
        html_content += """
            <div style="margin-top: 40px;">
                <h2 style="text-align: center; margin-bottom: 30px; color: #ff6b6b; font-size: 2em;">⚠️ Security Vulnerabilities</h2>
        """
        
        for severity in severity_order:
            if severity in vuln_by_severity:
                severity_items = vuln_by_severity[severity]
                severity_colors = {
                    'critical': 'background: linear-gradient(135deg, #c0392b, #a93226);',
                    'high': 'background: linear-gradient(135deg, #e74c3c, #c0392b);',
                    'medium': 'background: linear-gradient(135deg, #f39c12, #e67e22);',
                    'low': 'background: linear-gradient(135deg, #f1c40f, #f39c12);',
                    'info': 'background: linear-gradient(135deg, #3498db, #2980b9);'
                }
                severity_color = severity_colors.get(severity, 'background: #666;')
                safe_severity_id = f"vuln_{severity}"
                
                html_content += f"""
                <div class="category-section">
                    <div class="category-header" style="{severity_color}" onclick="toggleCategory('{safe_severity_id}')">
                        🚨 {severity.upper()} Vulnerabilities ({len(severity_items)} found)
                    </div>
                    <div class="category-content" id="{safe_severity_id}">
                        <table class="findings-table">
                            <thead>
                                <tr>
                                    <th style="width: 25%;">Type</th>
                                    <th style="width: 35%;">Value</th>
                                    <th style="width: 40%;">Location</th>
                                </tr>
                            </thead>
                            <tbody>
                """
                
                for vuln_label, vuln_value, vuln_location in severity_items:
                    # Escape HTML characters
                    escaped_label = vuln_label.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
                    escaped_value = vuln_value.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
                    escaped_location = vuln_location.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
                    html_content += f"""
                                <tr>
                                    <td><span class="vulnerability-type">{escaped_label}</span></td>
                                    <td><span class="finding-value">{escaped_value}</span></td>
                                    <td><span class="finding-location">{escaped_location}</span></td>
                                </tr>
                    """
                
                html_content += """
                            </tbody>
                        </table>
                    </div>
                </div>
                """
        
        html_content += "</div>"  # Close vulnerabilities section
    
    if not categorized_findings and not vulnerabilities:
        html_content += '<div class="no-findings">No findings or vulnerabilities detected.</div>'

    html_content += """
        </div>
    </div>
    <script>
        // Global state
        let allCategoriesExpanded = false;
        
        
        function toggleCategory(categoryId) {
            const content = document.getElementById(categoryId);
            const header = content.previousElementSibling;
            
            if (content && header) {
                const isExpanded = content.classList.contains('expanded');
                
                if (isExpanded) {
                    content.classList.remove('expanded');
                    header.classList.remove('expanded');
                    content.style.maxHeight = '0';
                } else {
                    content.classList.add('expanded');
                    header.classList.add('expanded');
                    content.style.maxHeight = 'none';
                }
            }
        }
        
        function expandAll() {
            const contents = document.querySelectorAll('.category-content');
            const headers = document.querySelectorAll('.category-header');
            
            contents.forEach(content => {
                content.classList.add('expanded');
                content.style.maxHeight = 'none';
            });
            
            headers.forEach(header => {
                header.classList.add('expanded');
            });
            
            allCategoriesExpanded = true;
        }
        
        function collapseAll() {
            const contents = document.querySelectorAll('.category-content');
            const headers = document.querySelectorAll('.category-header');
            
            contents.forEach(content => {
                content.classList.remove('expanded');
                content.style.maxHeight = '0';
            });
            
            headers.forEach(header => {
                header.classList.remove('expanded');
            });
            
            allCategoriesExpanded = false;
        }
        
        function exportFindings() {
            const findings = [];
            const tables = document.querySelectorAll('.findings-table');
            
            tables.forEach(table => {
                const category = table.closest('.category-section').querySelector('.category-header').textContent.split(' (')[0];
                const rows = table.querySelectorAll('tbody tr');
                
                rows.forEach(row => {
                    const cells = row.querySelectorAll('td');
                    if (cells.length >= 2) {
                        findings.push({
                            category: category,
                            value: cells[0].textContent.trim(),
                            location: cells[1].textContent.trim()
                        });
                    }
                });
            });
            
            const dataStr = JSON.stringify(findings, null, 2);
            const dataBlob = new Blob([dataStr], {type: 'application/json'});
            const url = URL.createObjectURL(dataBlob);
            const link = document.createElement('a');
            link.href = url;
            link.download = 'ferretjs_findings.json';
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            URL.revokeObjectURL(url);
        }
        
        // Initialize on page load
        document.addEventListener('DOMContentLoaded', function() {
            // Apply dark mode by default
            document.body.classList.add('dark-mode');
            
            // Add keyboard shortcuts
            document.addEventListener('keydown', function(e) {
                if (e.ctrlKey || e.metaKey) {
                    switch(e.key) {
                        case 'e':
                            e.preventDefault();
                            expandAll();
                            break;
                        case 'c':
                            e.preventDefault();
                            collapseAll();
                            break;
                    }
                }
            });
            
            // Add tooltips for keyboard shortcuts
            const buttons = document.querySelectorAll('.btn');
            buttons.forEach((btn, index) => {
                const shortcuts = ['Ctrl+D', 'Ctrl+E', 'Ctrl+C', ''];
                if (shortcuts[index]) {
                    btn.title = `${btn.textContent} (${shortcuts[index]})`;
                }
            });"""

    # Add Chart.js initialization if charts are enabled
    if include_charts and (categorized_findings or vuln_stats):
        html_content += f"""
            
            // Chart data for pattern findings and vulnerabilities
            const chartData = {json.dumps(chart_data)};
            const vulnChartData = {json.dumps(vuln_chart_data)};
            const timelineData = {json.dumps(timeline_data)};
            
            // Chart.js configuration
            try {{
                // Set Chart.js defaults if available
                if (Chart.defaults) {{
                    if (Chart.defaults.font) {{
                        Chart.defaults.font.family = "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif";
                        Chart.defaults.font.size = 14;
                    }}
                    if (Chart.defaults.color) {{
                        Chart.defaults.color = '#ffffff';
                    }}
                }}
            }} catch (error) {{
                console.warn('Chart.js defaults configuration failed:', error);
            }}
            
            // Fallback message display function
            function showFallbackMessage(canvasId, message) {{
                const canvas = document.getElementById(canvasId);
                if (canvas) {{
                    const container = canvas.parentElement;
                    const fallbackDiv = document.createElement('div');
                    fallbackDiv.className = 'chart-fallback';
                    fallbackDiv.style.cssText = `
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        height: 400px;
                        background-color: #f8f9fa;
                        border: 2px dashed #dee2e6;
                        border-radius: 8px;
                        color: #6c757d;
                        font-size: 16px;
                        font-weight: 500;
                        text-align: center;
                    `;
                    fallbackDiv.textContent = message;
                    canvas.style.display = 'none';
                    container.appendChild(fallbackDiv);
                }}
            }}
            
            // Interactive chart creation functions
            function createPieChart(canvasId, data, title) {{
                const ctx = document.getElementById(canvasId);
                if (!ctx) {{
                    console.error('Canvas element not found:', canvasId);
                    return null;
                }}
                if (!data || !data.labels || data.labels.length === 0) {{
                    console.error('Invalid chart data for', canvasId, ':', data);
                    return null;
                }}
                
                console.log('Creating pie chart for', canvasId, 'with data:', data);
                
                try {{
                    return new Chart(ctx, {{
                    type: 'pie',
                    data: {{
                        labels: data.labels,
                        datasets: [{{
                            data: data.counts,
                            backgroundColor: data.colors,
                            borderColor: '#ffffff',
                            borderWidth: 2,
                            hoverBorderWidth: 3,
                            hoverBorderColor: '#ffffff'
                        }}]
                    }},
                    options: {{
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {{
                            title: {{
                                display: true,
                                text: title,
                                font: {{
                                    size: 16,
                                    weight: 'bold'
                                }},
                                color: '#ffffff'
                            }},
                            legend: {{
                                position: 'bottom',
                                labels: {{
                                    color: '#ffffff',
                                    usePointStyle: true,
                                    padding: 20
                                }}
                            }},
                            tooltip: {{
                                callbacks: {{
                                    label: function(context) {{
                                        const label = context.label || '';
                                        const value = context.parsed;
                                        const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                        const percentage = ((value / total) * 100).toFixed(1);
                                        return `${{label}}: ${{value}} (${{percentage}}%)`;
                                    }}
                                }}
                            }}
                        }},
                        animation: {{
                            animateScale: true,
                            animateRotate: true
                        }}
                    }}
                }});
                }} catch (error) {{
                    console.error('Failed to create pie chart for', canvasId, ':', error);
                    return null;
                }}
            }}
            
            function createBarChart(canvasId, data, title) {{
                const ctx = document.getElementById(canvasId);
                if (!ctx || !data || !data.labels || data.labels.length === 0) {{
                    return null;
                }}
                
                return new Chart(ctx, {{
                    type: 'bar',
                    data: {{
                        labels: data.labels,
                        datasets: [{{
                            label: 'Count',
                            data: data.counts,
                            backgroundColor: data.colors,
                            borderColor: data.colors,
                            borderWidth: 1,
                            hoverBackgroundColor: data.colors.map(color => color + '80'),
                            hoverBorderColor: '#ffffff'
                        }}]
                    }},
                    options: {{
                        responsive: true,
                        maintainAspectRatio: true,
                        aspectRatio: 2,
                        plugins: {{
                            title: {{
                                display: true,
                                text: title,
                                font: {{
                                    size: 16,
                                    weight: 'bold'
                                }},
                                color: '#ffffff'
                            }},
                            legend: {{
                                display: false
                            }},
                            tooltip: {{
                                callbacks: {{
                                    label: function(context) {{
                                        return `${{context.label}}: ${{context.parsed.y}}`;
                                    }}
                                }}
                            }}
                        }},
                        scales: {{
                            y: {{
                                beginAtZero: true,
                                ticks: {{
                                    color: '#ffffff'
                                }},
                                grid: {{
                                    color: '#ffffff20'
                                }}
                            }},
                            x: {{
                                ticks: {{
                                    color: '#ffffff',
                                    maxRotation: 45
                                }},
                                grid: {{
                                    color: '#ffffff20'
                                }}
                            }}
                        }},
                        animation: {{
                            duration: 1000,
                            easing: 'easeInOutQuart'
                        }}
                    }}
                }});
            }}
            
            function createDoughnutChart(canvasId, data, title) {{
                const ctx = document.getElementById(canvasId);
                if (!ctx || !data || !data.labels || data.labels.length === 0) {{
                    return null;
                }}
                
                return new Chart(ctx, {{
                    type: 'doughnut',
                    data: {{
                        labels: data.labels,
                        datasets: [{{
                            data: data.counts,
                            backgroundColor: data.colors,
                            borderColor: '#ffffff',
                            borderWidth: 2,
                            hoverBorderWidth: 3,
                            hoverBorderColor: '#ffffff'
                        }}]
                    }},
                    options: {{
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {{
                            title: {{
                                display: true,
                                text: title,
                                font: {{
                                    size: 16,
                                    weight: 'bold'
                                }},
                                color: '#ffffff'
                            }},
                            legend: {{
                                position: 'bottom',
                                labels: {{
                                    color: '#ffffff',
                                    usePointStyle: true,
                                    padding: 20
                                }}
                            }},
                            tooltip: {{
                                callbacks: {{
                                    label: function(context) {{
                                        const label = context.label || '';
                                        const value = context.parsed;
                                        const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                        const percentage = ((value / total) * 100).toFixed(1);
                                        return `${{label}}: ${{value}} (${{percentage}}%)`;
                                    }}
                                }}
                            }}
                        }},
                        animation: {{
                            animateScale: true,
                            animateRotate: true
                        }}
                    }}
                }});
            }}
            
            // Enhanced chart initialization with proper loading detection
            let chartInitAttempts = 0;
            const maxInitAttempts = 10;
            
            function waitForChartJS() {{
                return new Promise((resolve, reject) => {{
                    const checkInterval = setInterval(() => {{
                        // Check for Chart.js in different formats (UMD, ES6, global)
                        const chartAvailable = (typeof Chart !== 'undefined' && Chart) || 
                                             (typeof window !== 'undefined' && window.Chart) ||
                                             (typeof Chart !== 'undefined' && Chart.Chart);
                        
                        if (chartAvailable) {{
                            clearInterval(checkInterval);
                            // Ensure Chart is globally available
                            if (typeof Chart === 'undefined' && window.Chart) {{
                                window.Chart = window.Chart;
                            }}
                            resolve();
                        }} else if (chartInitAttempts >= maxInitAttempts) {{
                            clearInterval(checkInterval);
                            reject(new Error('Chart.js failed to load after multiple attempts'));
                        }}
                        chartInitAttempts++;
                    }}, 300);
                }});
            }}
            
            function initializeCharts() {{
                // Display loading message
                const chartContainers = document.querySelectorAll('.chart-container');
                chartContainers.forEach(container => {{
                    const loadingDiv = container.querySelector('.chart-loading');
                    if (loadingDiv) {{
                        loadingDiv.style.display = 'block';
                        loadingDiv.innerHTML = '<div style="text-align: center; color: #fff; padding: 20px;">📊 Loading charts...</div>';
                    }}
                }});
                
                waitForChartJS().then(() => {{
                    try {{
                        // Hide loading messages
                        chartContainers.forEach(container => {{
                            const loadingDiv = container.querySelector('.chart-loading');
                            if (loadingDiv) {{
                                loadingDiv.style.display = 'none';
                            }}
                        }});
                        
                        // Create only the two specific charts requested
                        
                        // 1. Pattern Category Comparison chart
                        if (chartData && chartData.labels && chartData.labels.length > 0) {{
                            try {{
                                createBarChart('barChart', chartData, 'Pattern Category Comparison');
                            }} catch (error) {{
                                console.error('Failed to create pattern category comparison chart:', error);
                                showFallbackMessage('barChart', 'Pattern chart unavailable');
                            }}
                        }} else {{
                            showFallbackMessage('barChart', 'No pattern data available');
                        }}
                        
                        // 2. Vulnerability Count by Severity chart
                        if (vulnChartData && vulnChartData.labels && vulnChartData.labels.length > 0) {{
                            try {{
                                createBarChart('vulnBarChart', vulnChartData, 'Vulnerability Count by Severity');
                            }} catch (error) {{
                                console.error('Failed to create vulnerability count chart:', error);
                                showFallbackMessage('vulnBarChart', 'Vulnerability chart unavailable');
                            }}
                        }} else {{
                            showFallbackMessage('vulnBarChart', 'No vulnerability data available');
                        }}
                        
                        console.log('Charts initialized successfully');
                    }} catch (error) {{
                        console.error('Error initializing charts:', error);
                        // Show error message in chart containers
                        chartContainers.forEach(container => {{
                            const canvas = container.querySelector('canvas');
                            if (canvas) {{
                                const errorDiv = document.createElement('div');
                                errorDiv.style.cssText = 'text-align: center; color: #ff6b6b; padding: 20px; font-weight: bold;';
                                errorDiv.innerHTML = '⚠️ Chart loading failed. Please refresh the page.';
                                canvas.parentNode.replaceChild(errorDiv, canvas);
                            }}
                        }});
                    }}
                }}).catch(error => {{
                    console.error('Chart.js loading failed:', error);
                    // Show fallback message
                    chartContainers.forEach(container => {{
                        const loadingDiv = container.querySelector('.chart-loading');
                        if (loadingDiv) {{
                            loadingDiv.innerHTML = '<div style="text-align: center; color: #ff6b6b; padding: 20px;">📊 Charts unavailable. Data is still viewable in tables below.</div>';
                        }}
                    }});
                }});
            }}
            
            // Initialize charts when DOM is fully loaded
            if (document.readyState === 'loading') {{
                document.addEventListener('DOMContentLoaded', initializeCharts);
            }} else {{
                initializeCharts();
            }}"""

    html_content += """
        });
    </script>
</body>
</html>
"""
    
    # Inject website name into the report title
    if website_name:
        html_content = html_content.replace(
            "JavaScript Security Findings Report",
            f"JavaScript Security Findings Report of {website_name}"
        )
    
    try:
        with open(html_output_file, "w", encoding="utf-8") as f:
            f.write(html_content)
        log_success(f"HTML report saved to {html_output_file}")
    except Exception as e:
        log_error(f"Failed to save HTML report: {e}")

def process_file_vulnerabilities(file_path, vuln_patterns=None, retire_js_enabled=True):
    """Process a single file for vulnerabilities - thread-safe function"""
    try:
        file_vulns = scan_js_vulnerabilities(file_path)
        return file_path, file_vulns
    except Exception as e:
        log_error(f"Error scanning vulnerabilities in {file_path}: {e}")
        return file_path, []

def process_file_patterns(file_path, patterns, search_comments=False):
    """Process a single file for pattern matching - thread-safe function"""
    try:
        file_findings = []
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
            
            # Search for patterns
            for label, regex in patterns.items():
                try:
                    matches = re.findall(regex, content, re.MULTILINE)
                    if matches:
                        # Handle different types of matches
                        if label == "Comments":
                            # For comments, take the match as-is
                            for match in matches:
                                if len(match.strip()) > 10:  # Only meaningful comments
                                    file_findings.append((label, match.strip(), file_path))
                        else:
                            # For other patterns, handle tuples or strings
                            for match in matches:
                                if isinstance(match, tuple):
                                    # Take first non-empty element
                                    match_val = next((m for m in match if m), match[0])
                                else:
                                    match_val = match
                                file_findings.append((label, match_val, file_path))
                except re.error as e:
                    log_error(f"Regex error for pattern '{label}': {e}")
                    continue
        
        return file_path, file_findings
    except Exception as e:
        log_error(f"Failed to read {file_path}: {e}")
        return file_path, []

def enumerate_secrets(search_paths=["output", "bundles", "wayback-js"], output_file="findings.txt", html_output_file=None, search_comments=False, include_charts=False, scan_vulnerabilities=False, vuln_threads=None, website_name=None):
    """Enumerate secrets from extracted JS files with multi-threaded vulnerability scanning"""
    log_search(f"Enumerating secrets from JS files in: {', '.join(search_paths)}")
    
    patterns = get_enhanced_patterns()
    
    # Remove comments pattern if not requested
    if not search_comments:
        patterns.pop("Comments", None)
    
    findings = []
    vulnerabilities = []  # Separate list for vulnerabilities
    total_files = 0
    
    # Set default threads if not specified
    if vuln_threads is None:
        vuln_threads = multiprocessing.cpu_count()
    
    # Use thread-safe data structures
    from threading import Lock
    findings_lock = Lock()
    
    # Enhanced progress tracking with real-time stats
    class ProgressTracker:
        def __init__(self):
            self.start_time = time.time()
            self.vulnerability_count = 0
            self.critical_count = 0
            self.high_count = 0
            self.processed_files = 0
            self.lock = Lock()
            
        def update_vulnerability_count(self, vulnerabilities_found):
            with self.lock:
                self.vulnerability_count += len(vulnerabilities_found)
                for vuln in vulnerabilities_found:
                    severity = vuln.get('severity', 'low')
                    if severity == 'critical':
                        self.critical_count += 1
                    elif severity == 'high':
                        self.high_count += 1
                        
        def update_processed_files(self):
            with self.lock:
                self.processed_files += 1
                
        def get_eta(self, total_files):
            with self.lock:
                if self.processed_files == 0:
                    return "calculating..."
                elapsed = time.time() - self.start_time
                rate = self.processed_files / elapsed
                remaining = total_files - self.processed_files
                eta_seconds = remaining / rate if rate > 0 else 0
                return f"{eta_seconds:.1f}s"
                
        def get_stats(self):
            with self.lock:
                return {
                    'vulnerability_count': self.vulnerability_count,
                    'critical_count': self.critical_count,
                    'high_count': self.high_count,
                    'processed_files': self.processed_files
                }
    
    progress_tracker = ProgressTracker()
    vuln_lock = Lock()
    
    # Count total files first
    for search_path in search_paths:
        if os.path.exists(search_path):
            for root, _, files in os.walk(search_path):
                total_files += len([f for f in files if f.endswith('.js')])
    
    if total_files == 0:
        log_warning("No JavaScript files found to analyze")
        return [], []
    
    # Collect all JS files first
    js_files = []
    for search_path in search_paths:
        if os.path.exists(search_path):
            for root, _, files in os.walk(search_path):
                for file in files:
                    if file.endswith(".js"):
                        js_files.append(os.path.join(root, file))
    
    log_info(f"Found {len(js_files)} JavaScript files to analyze")
    log_info(f"Using {vuln_threads} threads for vulnerability scanning")
    
    # Process files with multi-threading
    with tqdm(total=total_files, desc="Analyzing files", colour='magenta', 
              bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}] {postfix}') as pbar:
        
        # Process pattern matching and vulnerability scanning in parallel
        def process_pattern_results(future):
            file_path, file_findings = future.result()
            with findings_lock:
                for finding in file_findings:
                    findings.append(finding)
                    dashboard_state.add_finding(finding[0], finding[1], finding[2])
            
            # Update progress tracking
            progress_tracker.update_processed_files()
            stats = progress_tracker.get_stats()
            eta = progress_tracker.get_eta(total_files)
            
            # Update progress bar with real-time stats
            pbar.set_postfix({
                'Vulns': stats['vulnerability_count'],
                'Critical': stats['critical_count'],
                'High': stats['high_count'],
                'ETA': eta
            })
            pbar.update(1)
        
        def process_vuln_results(future):
            file_path, file_vulns = future.result()
            with vuln_lock:
                vulnerabilities_found = []
                for vuln in file_vulns:
                    vuln_label = f"Vulnerability: {vuln['name']}"
                    vuln_value = vuln.get('match', vuln.get('version', 'Detected'))
                    vuln_severity = vuln.get('severity', 'medium')
                    
                    # Add to both lists for comprehensive reporting
                    findings.append((vuln_label, vuln_value, file_path))
                    vulnerabilities.append((vuln_label, vuln_value, file_path, vuln_severity))
                    dashboard_state.add_finding(vuln_label, vuln_value, file_path)
                    
                    # Add to vulnerability analytics
                    vulnerability_analytics.add_vulnerability(vuln, file_path)
                    vulnerabilities_found.append(vuln)
                
                # Update progress tracker with vulnerabilities found
                progress_tracker.update_vulnerability_count(vulnerabilities_found)
        
        # Use separate thread pools for pattern scanning and vulnerability scanning
        pattern_threads = min(4, len(js_files))  # Limit pattern threads for I/O bound operations
        
        # Process pattern matching
        with ThreadPoolExecutor(max_workers=pattern_threads) as pattern_executor:
            pattern_futures = []
            for js_file in js_files:
                future = pattern_executor.submit(process_file_patterns, js_file, patterns, search_comments)
                future.add_done_callback(process_pattern_results)
                pattern_futures.append(future)
            
            # Wait for pattern processing to complete
            for future in as_completed(pattern_futures):
                pass
        
        # Process vulnerability scanning if enabled
        if scan_vulnerabilities:
            pbar.set_description("Scanning vulnerabilities")
            pbar.reset(total=len(js_files))
            
            with ThreadPoolExecutor(max_workers=vuln_threads) as vuln_executor:
                vuln_futures = []
                for js_file in js_files:
                    future = vuln_executor.submit(process_file_vulnerabilities, js_file)
                    future.add_done_callback(process_vuln_results)
                    vuln_futures.append(future)
                
                # Wait for vulnerability processing to complete
                for future in as_completed(vuln_futures):
                    pbar.update(1)

    if findings:
        # Define color mapping for specific categories with enhanced vulnerability colors
        color_map = {
            # Vulnerability categories - high visibility colors
            "Vulnerability": f"{Back.RED}{Fore.WHITE}{Style.BRIGHT}",  # Bright white text on red background with bold
            "Vulnerability: XSS": f"{Back.RED}{Fore.YELLOW}{Style.BRIGHT}",  # Yellow on red for XSS
            "Vulnerability: SQL Injection": f"{Back.MAGENTA}{Fore.WHITE}{Style.BRIGHT}",  # White on magenta for SQL injection
            "Vulnerability: eval() Usage": f"{Back.RED}{Fore.CYAN}{Style.BRIGHT}",  # Cyan on red for eval
            "Vulnerability: innerHTML Assignment": f"{Back.YELLOW}{Fore.BLACK}{Style.BRIGHT}",  # Black on yellow for innerHTML
            "Vulnerability: document.write() Usage": f"{Back.BLUE}{Fore.WHITE}{Style.BRIGHT}",  # White on blue for document.write
            "Vulnerability: React dangerouslySetInnerHTML": f"{Back.RED}{Fore.GREEN}{Style.BRIGHT}",  # Green on red for React danger
            "Vulnerability: React JSX Injection": f"{Back.MAGENTA}{Fore.YELLOW}{Style.BRIGHT}",  # Yellow on magenta for JSX
            "Vulnerability: Prototype Pollution": f"{Back.CYAN}{Fore.BLACK}{Style.BRIGHT}",  # Black on cyan for prototype pollution
            "Vulnerability: CSRF": f"{Back.GREEN}{Fore.BLACK}{Style.BRIGHT}",  # Black on green for CSRF
            "Vulnerability: Command Injection": f"{Back.RED}{Fore.BLUE}{Style.BRIGHT}",  # Blue on red for command injection
            #"Vulnerability: Angular HTTP without sanitization": f"{Back.RED}{Fore.YELLOW}{Style.BRIGHT}",
            # Secret categories - warning colors
            "Password": Fore.RED,
            "Secret": Fore.MAGENTA,
            "Private Key": Fore.RED,
            "API Key": Fore.YELLOW,
            "AWS Access Key": Fore.YELLOW,
            "AWS Secret Key": Fore.RED,
            "JWT Token": Fore.MAGENTA,
            "Bearer Token": Fore.MAGENTA,
            "OAuth Token": Fore.MAGENTA,
            "Database URL": Fore.RED,
            "DB Password": Fore.RED,
            "DB Username": Fore.YELLOW,
            "URL": Fore.BLUE,
            "IP Address": Fore.CYAN,
            "Email": Fore.GREEN,
            "Comments": Fore.WHITE,
            "GitHub Token": Fore.YELLOW,
            "Slack Token": Fore.YELLOW,
            "Google API Key": Fore.YELLOW,
            "Stripe Key": Fore.RED,
        }
        
        # Rich-compatible pattern colors mapping
        pattern_colors = {
            # Vulnerability categories - high visibility colors
            "Vulnerability": "bold red",
            "Vulnerability: XSS": "bold red on yellow",
            "Vulnerability: SQL Injection": "bold white on magenta",
            "Vulnerability: eval() Usage": "bold cyan on red",
            "Vulnerability: innerHTML Assignment": "bold black on yellow",
            "Vulnerability: document.write() Usage": "bold white on blue",
            "Vulnerability: React dangerouslySetInnerHTML": "bold green on red",
            "Vulnerability: React JSX Injection": "bold yellow on magenta",
            "Vulnerability: Prototype Pollution": "bold black on cyan",
            "Vulnerability: CSRF": "bold black on green",
            "Vulnerability: Command Injection": "bold blue on red",
            "Vulnerability: Unsafe jQuery": "black on yellow",
            "Vulnerability: React setState with user input": "white on bold blue",
            "Vulnerability: Vue v-html": "white on bold red",
            "Vulnerability: Vue Router dynamic route": "white on cyan",
            "Vulnerability: React Props Validation Bypass": "white on black",
            "Vulnerability: Angular HTTP without sanitization": "bold green on red",
            
            # Secret categories - warning colors
            "Password": "red",
            "Secret": "magenta",
            "Private Key": "red",
            "API Key": "yellow",
            "AWS Access Key": "yellow",
            "AWS Secret Key": "red",
            "JWT Token": "magenta",
            "Bearer Token": "magenta",
            "OAuth Token": "magenta",
            "Database URL": "red",
            "DB Password": "red",
            "DB Username": "yellow",
            "URL": "blue",
            "IP Address": "cyan",
            "Email": "green",
            "Comments": "white",
            "GitHub Token": "yellow",
            "Slack Token": "yellow",
            "Google API Key": "yellow",
            "Stripe Key": "red",
        }
        
        # Sort findings by category for better output
        findings.sort(key=lambda x: x[0])
        
        # Group findings by pattern type for enhanced display
        from collections import defaultdict
        grouped_findings = defaultdict(list)
        for label, value, location in findings:
            grouped_findings[label].append({'match': value, 'file': location})
        
        # Sort pattern types for consistent output
        sorted_patterns = sorted(grouped_findings.items())
        
        with open(output_file, "w", encoding="utf-8") as f:
            # Enhanced Rich TUI display if console is available
            if console and RICH_AVAILABLE:
                # Print each pattern type with findings
                for pattern_type, items in sorted_patterns:
                    color = pattern_colors.get(pattern_type, "white")
                    count = len(items)
                    
                    # Print category header
                    console.print(f"\n[{color}]=== {pattern_type} ({count} findings) ===[/]")
                    
                    # Print each finding
                    for item in items:
                        clean_match = str(item['match']).strip()
                        # Don't truncate as much to show more detail
                        if len(clean_match) > 100:
                            clean_match = clean_match[:97] + "..."
                        
                        console.print(f"[{color}][{pattern_type}][/] [white]{clean_match}[/] [dim]-->[/] [cyan]{item['file']}[/]")
                        
                        # Write to file (plain text)
                        line = f"[{pattern_type}] {item['match']} --> {item['file']}"
                        f.write(line + "\n")
            else:
                # Fallback to original colorama display
                current_category = None
                for label, value, location in findings:
                    if current_category != label:
                        current_category = label
                        category_line = f"\n=== {label} ({sum(1 for x in findings if x[0] == label)} findings) ==="
                        print(f"\n{Fore.CYAN}{category_line}{Style.RESET_ALL}")
                        f.write(category_line + "\n")
                    
                    # Use color for terminal output - check for exact match first, then partial match
                    color = color_map.get(label, "")
                    
                    # If no exact match, check for partial matches (for specific vulnerability types)
                    if not color and label.startswith("Vulnerability:"):
                        for key in color_map:
                            if key.startswith("Vulnerability:") and key in label:
                                color = color_map[key]
                                break
                        
                        # If still no match, use generic vulnerability color
                        if not color:
                            color = color_map.get("Vulnerability", "")
                    colored_label = f"{color}[{label}]{Style.RESET_ALL}" if color else f"[{label}]"
                    
                    # Truncate long values for display
                    display_value = value if len(value) <= 100 else value[:100] + "..."
                    
                    line = f"[{label}] {value} --> {location}"
                    print(f"{colored_label} {display_value} --> {location}")
                    f.write(line + "\n")
        
        log_success(f"Found {len(findings)} matches across {len(set(f[0] for f in findings))} categories")
        
        if scan_vulnerabilities and vulnerabilities:
            log_success(f"Found {len(vulnerabilities)} vulnerabilities")
            # Print vulnerability summary
            vuln_summary = {}
            for _, _, _, severity in vulnerabilities:
                vuln_summary[severity] = vuln_summary.get(severity, 0) + 1
            
            for severity, count in sorted(vuln_summary.items()):
                log_warning(f"  {severity.upper()}: {count} vulnerabilities")
            
            # Generate vulnerability analytics and trends
            display_vulnerability_analytics()
            
            # Display risk assessment dashboard
            display_risk_dashboard()
            
            # Display smart security recommendations
            display_smart_recommendations()
        
        log_success(f"Results saved to {output_file}")
        
        if html_output_file:
            generate_html_report(findings, html_output_file, include_charts, vulnerabilities, website_name)
        
        # Return findings and vulnerabilities for interactive mode
        return findings, vulnerabilities
    else:
        log_warning("No secrets or tokens found.")
        return [], []

def main():
    print_banner()
    
    parser = argparse.ArgumentParser(
        description=f"{Fore.CYAN}🔍 Enhanced JavaScript source map enumeration tool for security testing.{Style.RESET_ALL}",
        epilog=f"""Examples:{Style.RESET_ALL}
  {Fore.WHITE}python ferretjs.py -u https://example.com
  {Fore.WHITE}python ferretjs.py -u https://example.com -s src/components
  {Fore.WHITE}python ferretjs.py -u https://example.com -e 
  {Fore.WHITE}python ferretjs.py -u https://example.com -e -oH report.html --vuln-scan
  {Fore.WHITE}python ferretjs.py -u https://example.com --proxy http://127.0.0.1:8080 -e -oH report.html --debug
  {Fore.WHITE}python ferretjs.py -u https://example.com --wayback-js -e -A --vuln-scan
  {Fore.WHITE}python ferretjs.py -u https://example.com -fs --flare-url http://127.0.0.1:8191 -e --vuln-scan
  {Fore.WHITE}python ferretjs.py -u https://example.com -cs -e -A --vuln-scan --debug
  {Fore.WHITE}python ferretjs.py --save-vt-api YOUR_API_KEY_HERE
  {Fore.WHITE}python ferretjs.py -u https://example.com --vt-api-key YOUR_KEY -e --vuln-scan{Style.RESET_ALL}

  {Fore.CYAN}New Features:{Style.RESET_ALL}
  {Fore.YELLOW}--debug{Style.RESET_ALL}      Enable verbose logging for troubleshooting
  {Fore.YELLOW}--vuln-scan{Style.RESET_ALL}  Enable vulnerability scanning with charts and retire.js
  {Fore.YELLOW}Rich Dashboard{Style.RESET_ALL} Real-time interactive CLI dashboard (auto-enabled)""",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    parser.add_argument("-u", "--url", help="Target site URL (e.g. https://example.com)")
    parser.add_argument("-s", "--src", help="Filter source folder (e.g. src/components)")
    parser.add_argument("--proxy", help="Proxy URL (e.g. http://127.0.0.1:8080)")
    parser.add_argument("-e", "--enumerate", action="store_true", help="Search for secrets, URLs, tokens, keys, etc.")
    parser.add_argument("-oH", "--output-html", help="Generate HTML report (e.g. report.html)")
    parser.add_argument("--no-verify-ssl", action="store_false", help="Disable SSL verification (use with caution)")
    parser.add_argument("--wayback-js", action="store_true", help="Fetch and download JS files from Wayback Machine CDX API and VirusTotal to wayback-js folder")
    parser.add_argument("--vt-api-key", help="VirusTotal API key for fetching additional JS files")
    parser.add_argument("--save-vt-api", help="Save VirusTotal API key to hidden config file")
    parser.add_argument("-fs", "--flaresolverr", action="store_true", help="Use FlareSolverr for bypassing Cloudflare")
    parser.add_argument("--flare-url", default=None, help="FlareSolverr URL (default: http://127.0.0.1:8191 if --flaresolverr used)")
    parser.add_argument("-cs", "--cloudscraper", action="store_true", help="Use cloudscraper for bypassing protection")
    parser.add_argument("-A", "--analyze-comments", action="store_true", help="Search for comments in JavaScript files")
    parser.add_argument("-t", "--threads", type=int, default=10, help="Number of threads for downloading (default: 10)")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode with verbose logging")
    parser.add_argument("--random-agent", action="store_true", help="Use random User-Agent strings for requests to avoid detection")
    parser.add_argument("--vuln-scan", action="store_true", help="Enable vulnerability scanning with visualization and retire.js integration")
    parser.add_argument("--vuln-threads", type=int, default=multiprocessing.cpu_count(), help=f"Number of threads for vulnerability scanning (default: {multiprocessing.cpu_count()})")
    parser.add_argument("--charts", action="store_true", help="Enable interactive charts in HTML report (automatically enabled with --vuln-scan)")
    parser.add_argument("--interactive", action="store_true", help="Enable interactive mode with preview and filtering options")
    parser.add_argument("--export-format", choices=['sarif', 'csv', 'json'], help="Export results in specified format for CI/CD integration")
    parser.add_argument("--export-file", type=str, help="Output file for exported results (default: ferretjs_export.{format})")
    
    args = parser.parse_args()
    
    # Set debug mode and random agent mode
    global debug_mode, random_agent_enabled
    debug_mode = args.debug
    random_agent_enabled = args.random_agent

    # Log random agent mode if enabled
    if random_agent_enabled:
        log_info("Random User-Agent mode enabled - using randomized User-Agent strings")

    # ── FlareSolverr default & health-check --------------------------
    # ── Validate FlareSolverr mode ------------------------------------------------

    if args.flaresolverr:
        if not args.flare_url:
            args.flare_url = "http://127.0.0.1:8191"

        log_info(f"FlareSolverr mode enabled - trying {args.flare_url}")

        flare_url = args.flare_url or "http://0.0.0.0:8191"
        flare_health = f"{flare_url.rstrip('/')}/health"
        try:
            response = requests.get(flare_health, timeout=5)
            if response.status_code == 200 and response.json().get("status") == "ok":
                log_success("Connected to FlareSolverr successfully ✅")
            else:
                raise ValueError("Invalid response from FlareSolverr")
        except Exception as e:
            msg = (
                f"\n{Fore.RED}[-] FlareSolverr server unreachable at {args.flare_url}\n"
                f"    • Make sure FlareSolverr is running\n"
                f"    • If on a different port or host, use --flare-url <URL>{Style.RESET_ALL}\n"
                f"    • Continuing without FlareSolverr...\n"
            )
            print(msg, flush=True)
            # Instead of return, just warn and continue
            args.flaresolverr = False
            args.flare_url = None

    # Handle VirusTotal API key saving
    if args.save_vt_api:
        if save_vt_api_key(args.save_vt_api):
            print(f"{Fore.GREEN}✓ VirusTotal API key saved successfully!{Style.RESET_ALL}")
            print(f"{Fore.CYAN}💡 You can now use it with --vt-api-key or load automatically{Style.RESET_ALL}")
        return

    # URL is required for scanning operations
    if not args.url:
        parser.error("URL is required for scanning operations. Use -u/--url to specify target.")

    # Set up debug logging with URL-specific filename
    debug_file = setup_logging(args.url)

    # Try to load saved VT API key if none provided
    vt_api_key = args.vt_api_key
    if not vt_api_key:
        saved_key = load_vt_api_key()
        if saved_key:
            vt_api_key = saved_key
            log_info("Using saved VirusTotal API key from config")

    # Validate cloudscraper setup
    if args.cloudscraper:
        try:
            import cloudscraper
            log_info("CloudScraper mode enabled")
        except ImportError:
            log_error("cloudscraper not installed. Install with: pip install cloudscraper")
            return

    # Setup proxy
    proxies = {"http": args.proxy, "https": args.proxy} if args.proxy else None
    if proxies:
        log_info(f"Using proxy: {args.proxy}")
        if not args.no_verify_ssl:
            log_warning("SSL verification is enabled with proxy - this may cause issues with Burp Suite")
            log_warning("Consider using --no-verify-ssl flag when using proxy with Burp Suite")
        else:
            log_info("SSL verification disabled for proxy compatibility")
        
        # Test proxy connection
        try:
            test_response = requests.get('https://httpbin.org/ip', proxies=proxies, verify=args.no_verify_ssl, timeout=10)
            if test_response.status_code == 200:
                log_success("Proxy connection test successful")
                log_debug(f"Proxy response: {test_response.text.strip()}")
            else:
                log_warning(f"Proxy test returned status code: {test_response.status_code}")
        except Exception as e:
            log_error(f"Proxy connection test failed: {e}")
            log_warning("Continuing with proxy configuration, but requests may fail")

    # Parse domain from URL
    domain = urlparse(args.url).netloc
    
    # Create website-specific output folder
    website_name = get_website_name(args.url)
    website_folder = website_name
    os.makedirs(website_folder, exist_ok=True)
    log_info(f"Output folder created: {website_folder}")
    
    animate_loading("Initializing FerretJS Enhanced", 1)
    
    # Initialize dashboard if Rich is available
    dashboard_layout = None
    if RICH_AVAILABLE and not debug_mode:
        dashboard_layout = create_dashboard()
        log_info("Interactive dashboard initialized")
    
    # Collect all JS URLs
    all_js_urls = []
    
    # Get JS bundles from main site
    flare_url = args.flare_url if args.flaresolverr else None
    js_bundles = get_js_bundle_urls(args.url, proxies, args.no_verify_ssl, flare_url, args.cloudscraper)
    all_js_urls.extend(js_bundles)
    log_success(f"Found {len(js_bundles)} JS bundles from main site")

    # Auto-enable wayback-js if no JS files found from main site
    if not js_bundles and not args.wayback_js:
        log_warning("No JS files found from main site - automatically enabling wayback-js mode")
        print(f"{Fore.YELLOW}[!] No JS bundles found from the main site{Style.RESET_ALL}")
        print(f"{Fore.CYAN}[+] Automatically enabling --wayback-js to fetch from Wayback Machine{Style.RESET_ALL}")
        args.wayback_js = True

    # Get JS URLs from Wayback Machine and VirusTotal
    wayback_js_files = []
    if args.wayback_js:
        animate_loading("Fetching from Wayback CDX + VirusTotal", 2)
        js_urls = fetch_all_js_urls(domain, vt_api_key)
        all_js_urls.extend(js_urls)
        
        # Download Wayback/VirusTotal JS files to wayback-js folder
        if js_urls:
            log_info(f"Downloading {len(js_urls)} JS files from Wayback/VirusTotal")
            wayback_folder = os.path.join(website_folder, "wayback-js")
            os.makedirs(wayback_folder, exist_ok=True)
            
            def download_wayback_js(url):
                try:
                    # Check if URL is already processed to avoid duplicates
                    parsed_url = urlparse(url)
                    domain = parsed_url.netloc.replace('.', '_').replace(':', '_')
                    url_hash = abs(hash(url)) % 10000
                    potential_filename = f"{domain}_{url_hash}.js"
                    
                    # Check if file already exists
                    if os.path.exists(os.path.join(wayback_folder, potential_filename)):
                        log_debug(f"File already exists for {url}, skipping download")
                        return os.path.join(wayback_folder, potential_filename)
                    
                    return download_file(url, wayback_folder, proxies, args.no_verify_ssl)
                except Exception as e:
                    log_error(f"Failed to download {url}: {e}")
                    return None
            
            with ThreadPoolExecutor(max_workers=args.threads) as executor:
                futures = [executor.submit(download_wayback_js, url) for url in js_urls]
                
                with tqdm(total=len(futures), desc="Downloading Wayback JS", colour='cyan') as pbar:
                    for future in as_completed(futures):
                        result = future.result()
                        if result:
                            wayback_js_files.append(result)
                        pbar.update(1)
            
            log_success(f"Downloaded {len(wayback_js_files)} JS files to wayback-js folder")
            
            # Log download statistics
            successful_downloads = len([f for f in wayback_js_files if f])
            failed_downloads = len(js_urls) - successful_downloads
            
            if successful_downloads > 0:
                log_info(f"Successfully downloaded: {successful_downloads} files")
            if failed_downloads > 0:
                log_warning(f"Failed to download: {failed_downloads} files")
        
    # Remove duplicates
    all_js_urls = list(set(all_js_urls))
    log_info(f"Total unique JS URLs found: {len(all_js_urls)}")

    # Download JS bundles and extract source maps
    if js_bundles:
        log_info(f"Processing {len(js_bundles)} JS bundles from main site")
        bundles_folder = os.path.join(website_folder, "bundles")
        os.makedirs(bundles_folder, exist_ok=True)
        
        def process_js_bundle(js_url):
            js_path = download_file(js_url, bundles_folder, proxies, args.no_verify_ssl)
            if js_path:
                source_map = try_download_map(js_url, proxies, args.no_verify_ssl)
                if source_map:
                    output_folder = os.path.join(website_folder, "output")
                    extract_sources_from_map(source_map, output_folder, filter_folder=args.src)
                return js_path
            return None
        
        with ThreadPoolExecutor(max_workers=args.threads) as executor:
            futures = [executor.submit(process_js_bundle, url) for url in js_bundles]
            bundle_results = []
            with tqdm(total=len(futures), desc=f"{Fore.CYAN}[+] Cooking...{Style.RESET_ALL}", colour='cyan') as pbar:
                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        bundle_results.append(result)
                    pbar.update(1)
        
        log_success(f"Successfully processed {len(bundle_results)} JS bundles")

    # Enumerate secrets if requested
    if args.enumerate:
        animate_loading("Preparing secret enumeration", 1)
        
        # Determine which folders to search
        search_folders = []
        output_path = os.path.join(website_folder, "output")
        bundles_path = os.path.join(website_folder, "bundles")
        wayback_path = os.path.join(website_folder, "wayback-js")
        
        if os.path.exists(output_path):
            search_folders.append(output_path)
        if os.path.exists(bundles_path):
            search_folders.append(bundles_path)
        if os.path.exists(wayback_path):
            search_folders.append(wayback_path)
        
        if search_folders:
            # Update output file paths to use website folder
            output_txt_file = os.path.join(website_folder, "findings.txt")
            html_output_file = None
            if args.output_html:
                html_output_file = os.path.join(website_folder, args.output_html)
            
            findings, vulnerabilities = enumerate_secrets(
                search_paths=search_folders,
                output_file=output_txt_file,
                html_output_file=html_output_file,
                search_comments=args.analyze_comments,
                include_charts=args.charts or args.vuln_scan,  # Enable charts when --charts or --vuln-scan is used
                scan_vulnerabilities=args.vuln_scan,
                vuln_threads=args.vuln_threads,
                website_name=website_name
            )
            
            # Launch interactive mode if requested
            if args.interactive and (findings or vulnerabilities):
                interactive_mode(findings, vulnerabilities)
            
            # Export results in specified format for CI/CD integration
            if args.export_format and (findings or vulnerabilities):
                export_file = args.export_file
                if export_file and not os.path.isabs(export_file):
                    export_file = os.path.join(website_folder, export_file)
                elif not export_file:
                    # Set default export file in website folder
                    export_file = os.path.join(website_folder, f"ferretjs_export.{args.export_format}")
                export_results_cicd(findings, vulnerabilities, args.export_format, export_file)
        else:
            log_warning("No folders found to search for secrets")

    log_success("FerretJS Enhanced execution completed!")
    print(f"\n{Fore.GREEN}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}🎯 Summary:{Style.RESET_ALL}")
    print(f"   • JS bundles found: {len(js_bundles)}")
    if args.wayback_js:
        print(f"   • Wayback/VirusTotal JS files downloaded: {len(wayback_js_files)}")
        if os.path.exists("wayback-js"):
            wayback_file_count = len([f for f in os.listdir("wayback-js") if f.endswith('.js')])
            print(f"   • Files in wayback-js folder: {wayback_file_count}")
    print(f"   • Total unique URLs found: {len(all_js_urls)}")
    
    # Show search folders summary
    search_folders = []
    if os.path.exists("output"):
        search_folders.append("output")
    if os.path.exists("bundles"):
        search_folders.append("bundles")
    if os.path.exists("wayback-js"):
        search_folders.append("wayback-js")
    
    if search_folders:
        print(f"   • Folders analyzed: {', '.join(search_folders)}")
    
    print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}")

if __name__ == "__main__":
    main()