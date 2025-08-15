#!/usr/bin/env python3
"""ASCII Art Hunter - Discover and extract clever ASCII art from the web.

This script orchestrates the web fetching tool to find ASCII art sources
and extract interesting patterns, including potential hidden data.
"""
import asyncio
import json
import sys
from pathlib import Path
from typing import List, Dict
import httpx

# Add parent directory to path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from agents.analyst.ascii_extractor import ASCIIArtExtractor


class ASCIIArtHunter:
    """Orchestrates ASCII art discovery using the web fetching tool."""
    
    def __init__(self, tool_url: str = "http://localhost:8765"):
        self.tool_url = tool_url
        self.extractor = ASCIIArtExtractor()
        self.results_dir = Path("out/ascii_art")
        self.results_dir.mkdir(parents=True, exist_ok=True)
        
    def get_ascii_sources(self) -> List[Dict[str, str]]:
        """Get a curated list of ASCII art sources."""
        return [
            # Classic ASCII art archives
            {"url": "https://www.asciiart.eu/", "type": "archive"},
            {"url": "https://ascii.co.uk/art", "type": "gallery"},
            {"url": "http://www.ascii-art.de/", "type": "collection"},
            
            # Technical ASCII (diagrams, charts)
            {"url": "https://asciiflow.com/", "type": "technical"},
            {"url": "https://monodraw.helftone.com/", "type": "diagrams"},
            
            # ASCII in documentation
            {"url": "https://www.kernel.org/doc/Documentation/", "type": "docs"},
            {"url": "https://docs.python.org/3/", "type": "docs"},
            
            # Retro computing
            {"url": "https://www.bbsdocumentary.com/", "type": "retro"},
            {"url": "https://16colo.rs/", "type": "ansi_art"},
            
            # Code repositories with ASCII
            {"url": "https://github.com/topics/ascii-art", "type": "code"},
            {"url": "https://github.com/sindresorhus/awesome", "type": "readme"},
            
            # Forums and communities
            {"url": "https://www.reddit.com/r/ASCII/top/?t=all", "type": "community"},
            {"url": "https://news.ycombinator.com/item?id=13283851", "type": "discussion"},
            
            # Easter eggs and hidden art
            {"url": "https://en.wikipedia.org/wiki/List_of_Easter_eggs_in_software", "type": "easter_eggs"},
            
            # NFO files and warez scene
            {"url": "https://defacto2.net/home", "type": "nfo_art"},
            
            # Text mode demos
            {"url": "https://www.pouet.net/prodlist.php?type%5B%5D=artpack", "type": "demoscene"}
        ]
    
    async def fetch_page(self, url: str) -> Optional[Dict]:
        """Fetch a page using the web tool."""
        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                response = await client.post(
                    f"{self.tool_url}/mcp/fetch",
                    json={
                        "url": url,
                        "render_js": False,  # ASCII art usually doesn't need JS
                        "extract": True
                    }
                )
                response.raise_for_status()
                return response.json()
            except Exception as e:
                print(f"Error fetching {url}: {e}")
                return None
    
    async def hunt_ascii_art(self):
        """Main hunting routine."""
        sources = self.get_ascii_sources()
        all_findings = []
        
        print(f"🎯 Starting ASCII Art Hunt across {len(sources)} sources...")
        
        for source in sources:
            print(f"\n📡 Fetching: {source['url']} ({source['type']})")
            
            # Fetch the page
            result = await self.fetch_page(source['url'])
            if not result or not result.get('content'):
                print(f"  ❌ Failed to fetch")
                continue
                
            # Extract ASCII art
            print(f"  🔍 Analyzing content...")
            ascii_blocks = self.extractor.extract_ascii_art(result['content'])
            
            if ascii_blocks:
                print(f"  ✅ Found {len(ascii_blocks)} ASCII art blocks!")
                
                # Filter for clever ones
                clever_blocks = self.extractor.find_clever_ascii(ascii_blocks)
                if clever_blocks:
                    print(f"  🌟 {len(clever_blocks)} are particularly clever!")
                    
                    for block in clever_blocks:
                        finding = {
                            "source_url": source['url'],
                            "source_type": source['type'],
                            "ascii_art": block
                        }
                        all_findings.append(finding)
                        
                        # Check for hidden data
                        if block.get('hidden_data'):
                            print(f"  🔐 Hidden data detected: {list(block['hidden_data'].keys())}")
                
                # Save individual source results
                self._save_source_results(source, ascii_blocks)
            else:
                print(f"  ⚠️  No ASCII art detected")
        
        # Save consolidated findings
        self._save_all_findings(all_findings)
        
        print(f"\n\n🏁 Hunt complete! Found {len(all_findings)} clever ASCII art pieces.")
        print(f"📁 Results saved to: {self.results_dir}")
        
        return all_findings
    
    def _save_source_results(self, source: Dict, blocks: List[Dict]):
        """Save results from a single source."""
        filename = source['url'].replace('https://', '').replace('/', '_')[:50] + '.json'
        filepath = self.results_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump({
                "source": source,
                "ascii_blocks": blocks,
                "count": len(blocks)
            }, f, indent=2, ensure_ascii=False)
    
    def _save_all_findings(self, findings: List[Dict]):
        """Save all clever findings to a master file."""
        # JSON format
        with open(self.results_dir / 'clever_ascii_art.json', 'w', encoding='utf-8') as f:
            json.dump(findings, f, indent=2, ensure_ascii=False)
        
        # Human-readable format
        with open(self.results_dir / 'clever_ascii_art.txt', 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("CLEVER ASCII ART DISCOVERIES\n")
            f.write("=" * 80 + "\n\n")
            
            for i, finding in enumerate(findings, 1):
                art = finding['ascii_art']
                f.write(f"\n### Discovery #{i} ###\n")
                f.write(f"Source: {finding['source_url']}\n")
                f.write(f"Type: {art['type']}\n")
                f.write(f"Dimensions: {art['dimensions']['width']}x{art['dimensions']['height']}\n")
                f.write(f"Cleverness Score: {art.get('cleverness_score', 'N/A')}\n")
                
                if art.get('hidden_data'):
                    f.write(f"Hidden Data: {', '.join(art['hidden_data'].keys())}\n")
                
                if art.get('extractable_text'):
                    f.write(f"Embedded Text: {', '.join(art['extractable_text'][:3])}\n")
                
                f.write("\n" + "-" * 40 + "\n")
                f.write(art['content'])
                f.write("\n" + "-" * 40 + "\n")
    
    async def search_specific_patterns(self, pattern_type: str):
        """Search for specific types of ASCII patterns."""
        specific_searches = {
            "diagrams": [
                "https://www.google.com/search?q=ascii+flow+diagram+site:github.com",
                "https://www.google.com/search?q=ascii+network+diagram+filetype:txt"
            ],
            "hidden": [
                "https://www.google.com/search?q=ascii+art+steganography",
                "https://www.google.com/search?q=ascii+art+hidden+message"
            ],
            "technical": [
                "https://www.google.com/search?q=ascii+art+circuit+diagram",
                "https://www.google.com/search?q=ascii+protocol+diagram"
            ]
        }
        
        # Note: You'd need to implement search result parsing
        # or use a search API for this to work properly
        print(f"Pattern-specific search for '{pattern_type}' would target:")
        for url in specific_searches.get(pattern_type, []):
            print(f"  - {url}")


async def main():
    """Run the ASCII art hunter."""
    hunter = ASCIIArtHunter()
    
    # Check if the tool is running
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{hunter.tool_url}/healthz")
            if response.status_code != 200:
                print("❌ Web fetching tool is not responding. Please start it first:")
                print("   make docker-up")
                return
    except:
        print("❌ Cannot connect to web fetching tool at http://localhost:8765")
        print("   Please start it first: make docker-up")
        return
    
    # Run the hunt
    findings = await hunter.hunt_ascii_art()
    
    # Show summary
    if findings:
        print("\n📊 Summary of Clever Discoveries:")
        
        # Group by type
        by_type = {}
        for f in findings:
            art_type = f['ascii_art']['type']
            by_type[art_type] = by_type.get(art_type, 0) + 1
        
        for art_type, count in sorted(by_type.items(), key=lambda x: x[1], reverse=True):
            print(f"  - {art_type}: {count}")
        
        # Hidden data summary
        hidden_count = sum(1 for f in findings if f['ascii_art'].get('hidden_data'))
        if hidden_count:
            print(f"\n🔐 {hidden_count} pieces contain hidden data!")


if __name__ == "__main__":
    asyncio.run(main())