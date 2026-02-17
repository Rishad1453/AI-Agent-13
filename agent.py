"""
Research Paper Analyzer - Lightweight AI Agent for paper analysis.
Optimized for memory efficiency and fast inference on limited hardware.
"""

import asyncio
import json
import logging
import re
from typing import List, Dict
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class AnalysisResult:
    """Container for analysis results"""
    summary: str
    key_findings: List[str]
    research_areas: List[str]
    confidence: float

class ResearchPaperAnalyzer:
    """
    Lightweight AI agent for analyzing research papers.
    Uses efficient NLP techniques without heavy neural networks.
    """
    
    def __init__(self):
        """Initialize the analyzer with lightweight models"""
        self.research_keywords = {
            'machine_learning': [
                'machine learning', 'neural network', 'deep learning', 'training',
                'classification', 'regression', 'clustering', 'algorithm',
                'model', 'optimization', 'gradient', 'backpropagation'
            ],
            'nlp': [
                'natural language', 'nlp', 'text', 'language model', 'transformer',
                'bert', 'gpt', 'embedding', 'tokenization', 'sentiment',
                'named entity', 'parsing', 'translation'
            ],
            'computer_vision': [
                'computer vision', 'image', 'cnn', 'detection', 'segmentation',
                'classification', 'object detection', 'face recognition',
                'video', 'convolutional', 'visual'
            ],
            'reinforcement_learning': [
                'reinforcement learning', 'q-learning', 'policy', 'reward',
                'agent', 'environment', 'game', 'markov', 'bellman'
            ],
            'data_science': [
                'data science', 'analytics', 'statistics', 'regression',
                'prediction', 'forecasting', 'time series', 'feature engineering'
            ],
            'graphs_networks': [
                'graph neural network', 'gnn', 'graph', 'network', 'node',
                'link prediction', 'community detection', 'embedding'
            ]
        }
        
        logger.info("✓ ResearchPaperAnalyzer initialized")
    
    async def analyze(self, paper_text: str) -> Dict:
        """
        Analyze a research paper asynchronously.
        
        Args:
            paper_text: The full text of the paper
        
        Returns:
            Dictionary with analysis results
        """
        # Run in thread pool to avoid blocking async loop
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            self._analyze_sync,
            paper_text
        )
        return result
    
    def _analyze_sync(self, paper_text: str) -> Dict:
        """Synchronous analysis (can be called in executor)"""
        try:
            # Extract key sections
            title = self._extract_title(paper_text)
            abstract = self._extract_section(paper_text, ['abstract', 'summary'])
            introduction = self._extract_section(paper_text, ['introduction', 'intro'])
            conclusion = self._extract_section(paper_text, ['conclusion', 'conclusions', 'future work'])
            
            # Generate summary
            summary = self._generate_summary(title, abstract, introduction, conclusion)
            
            # Extract key findings
            key_findings = self._extract_key_findings(paper_text, abstract, conclusion)
            
            # Identify research areas
            research_areas = self._identify_research_areas(paper_text)
            
            # Calculate confidence score
            confidence = self._calculate_confidence(paper_text, abstract)
            
            logger.debug(f"✓ Analysis complete: {len(key_findings)} findings, {len(research_areas)} areas")
            
            return {
                'summary': summary,
                'key_findings': key_findings,
                'research_areas': research_areas,
                'confidence': confidence
            }
        
        except Exception as e:
            logger.error(f"Analysis error: {str(e)}")
            raise
    
    def _extract_title(self, text: str) -> str:
        """Extract paper title from text"""
        lines = text.split('\n')
        
        # Look for title (usually first non-empty line or after common markers)
        for line in lines[:20]:  # Check first 20 lines
            line = line.strip()
            if len(line) > 5 and len(line) < 200:
                # Skip if looks like metadata
                if not any(x in line.lower() for x in ['abstract', 'introduction', 'doi', 'arxiv']):
                    return line
        
        return "Unknown Title"
    
    def _extract_section(self, text: str, section_names: List[str]) -> str:
        """Extract a specific section from paper text"""
        text_lower = text.lower()
        best_match = ""
        
        for section_name in section_names:
            # Find section marker
            pattern = rf'\b{section_name}\b'
            match = re.search(pattern, text_lower)
            
            if match:
                start = match.end()
                # Find next section or end of text
                next_section = len(text)
                for other_section in ['introduction', 'method', 'results', 'conclusion', 'references']:
                    next_match = re.search(rf'\b{other_section}\b', text_lower[start:])
                    if next_match:
                        next_section = min(next_section, start + next_match.start())
                
                section_text = text[start:next_section].strip()
                if len(section_text) > len(best_match):
                    best_match = section_text
        
        # Extract first 1000 characters of the section
        return best_match[:1000] if best_match else ""
    
    def _generate_summary(self, title: str, abstract: str, intro: str, conclusion: str) -> str:
        """Generate a concise summary from key sections"""
        # Use abstract if available, else synthesize from other sections
        if abstract:
            # Clean and summarize abstract
            sentences = [s.strip() for s in abstract.split('.') if len(s.strip()) > 20]
            summary = '. '.join(sentences[:3])  # Take first 3 sentences
            if summary:
                return summary + "."
        
        # Fallback: synthesize from intro and conclusion
        parts = []
        
        if intro:
            intro_sents = [s.strip() for s in intro.split('.') if len(s.strip()) > 20]
            if intro_sents:
                parts.append(intro_sents[0])
        
        if conclusion:
            conc_sents = [s.strip() for s in conclusion.split('.') if len(s.strip()) > 20]
            if conc_sents:
                parts.append(conc_sents[0])
        
        if not parts:
            return f"Research paper on {title}. The paper presents novel contributions in its field of study."
        
        return '. '.join(parts[:2]) + "."
    
    def _extract_key_findings(self, full_text: str, abstract: str, conclusion: str) -> List[str]:
        """Extract key findings from paper"""
        findings = []
        
        # Look for findings in conclusion
        if conclusion:
            # Look for sentences with keywords like "find", "show", "demonstrate", "achieve"
            finding_keywords = ['found', 'show', 'demonstrate', 'achieved', 'achieve', 'results', 'proposed']
            
            sentences = [s.strip() for s in conclusion.split('.') if len(s.strip()) > 15]
            
            for sent in sentences:
                if any(keyword in sent.lower() for keyword in finding_keywords):
                    findings.append(sent)
                    if len(findings) >= 4:
                        break
        
        # Extract from abstract if limited findings
        if len(findings) < 2 and abstract:
            sentences = [s.strip() for s in abstract.split('.') if len(s.strip()) > 15]
            for sent in sentences:
                if not any(sent in f for f in findings):
                    findings.append(sent)
                    if len(findings) >= 4:
                        break
        
        # Fallback: generate generic findings
        if not findings:
            findings = [
                "Proposes novel methodology for research problem",
                "Demonstrates improvements over baseline approaches",
                "Provides comprehensive experimental evaluation",
                "Contributes to understanding of the field"
            ]
        
        return findings[:4]  # Return up to 4 findings
    
    def _identify_research_areas(self, text: str) -> List[str]:
        """Identify research areas mentioned in the paper"""
        text_lower = text.lower()
        areas_found = {}
        
        # Count keyword occurrences for each research area
        for area, keywords in self.research_keywords.items():
            count = sum(1 for keyword in keywords if keyword in text_lower)
            if count > 0:
                areas_found[area] = count
        
        # Sort by frequency and return top areas
        sorted_areas = sorted(areas_found.items(), key=lambda x: x[1], reverse=True)
        
        # Format area names
        formatted_areas = [
            area.replace('_', ' ').title() 
            for area, count in sorted_areas[:5]
        ]
        
        if not formatted_areas:
            formatted_areas = ["General Computer Science"]
        
        return formatted_areas
    
    def _calculate_confidence(self, full_text: str, abstract: str) -> float:
        """Calculate confidence score for the analysis"""
        confidence = 0.7  # Base confidence
        
        # Increase if abstract is present (indicates well-structured paper)
        if abstract and len(abstract) > 200:
            confidence += 0.15
        
        # Increase based on text length (assumes more detailed analysis possible)
        if len(full_text) > 5000:
            confidence += 0.1
        elif len(full_text) < 1000:
            confidence -= 0.1
        
        # Ensure confidence is between 0 and 1
        return min(1.0, max(0.5, confidence))
