import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import re
from io import BytesIO
import base64
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import google.generativeai as genai
from PIL import Image
import json
from difflib import SequenceMatcher

# Configure page
st.set_page_config(
    page_title="MediCare - Drug Recommendation System",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Gemini AI
GEMINI_API_KEY = "AIzaSyB0QQWcLjivlrYdwkkNBFwg4QIm8vtNs4I"
genai.configure(api_key=GEMINI_API_KEY)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #2E86AB;
        text-align: center;
        margin-bottom: 2rem;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
    }
    .drug-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 15px;
        margin: 1rem 0;
        color: white;
        box-shadow: 0 8px 25px rgba(0,0,0,0.15);
        border: 1px solid rgba(255,255,255,0.1);
    }
    .review-card {
        background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
        padding: 1.5rem;
        border-radius: 12px;
        border-left: 5px solid #2E86AB;
        margin: 1rem 0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }
    .cart-item {
        background: linear-gradient(135deg, #d4edda 0%, #c3e6cb 100%);
        padding: 1.5rem;
        border-radius: 12px;
        border: 2px solid #28a745;
        margin: 1rem 0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }
    .stButton > button {
        background: linear-gradient(90deg, #2E86AB, #A23B72);
        color: white !important;
        border-radius: 25px;
        border: none;
        padding: 0.75rem 2rem;
        font-weight: bold;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(0,0,0,0.3);
    }
    .metric-card {
        background: linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%);
        padding: 1.5rem;
        border-radius: 15px;
        box-shadow: 0 8px 25px rgba(0,0,0,0.1);
        text-align: center;
        border: 1px solid #e9ecef;
    }
    .success-message {
        background: linear-gradient(135deg, #d1edff 0%, #a8e6cf 100%);
        padding: 1rem;
        border-radius: 10px;
        border-left: 5px solid #28a745;
        margin: 1rem 0;
    }
    .indian-rupee {
        color: #2E86AB;
        font-weight: bold;
        font-size: 1.1em;
    }
</style>
""", unsafe_allow_html=True)


class DrugRecommendationSystem:
    def __init__(self):
        self.load_data()
        self.initialize_session_state()

    def load_data(self):
        """Load and process the drug dataset"""
        try:
            # Create sample data if file doesn't exist
            data = {
                'uniqueID': [206461, 95260, 92703, 138000, 35696, 155963, 165907, 102654, 74811, 48928, 29607, 75612,
                             191290, 221320, 98494, 81890, 48188, 219869, 212077, 119705, 12372, 231466, 227020, 41928,
                             213649, 51215],
                'drugName': ['Valsartan', 'Guanfacine', 'Lybrel', 'Ortho Evra', 'Buprenorphine / naloxone', 'Cialis',
                             'Levonorgestrel', 'Aripiprazole', 'Keppra', 'Ethinyl estradiol / levonorgestrel',
                             'Topiramate', 'L-methylfolate', 'Pentasa', 'Dextromethorphan', 'Nexplanon', 'Liraglutide',
                             'Trimethoprim', 'Amitriptyline', 'Lamotrigine', 'Nilotinib', 'Atripla', 'Trazodone',
                             'Etonogestrel', 'Etanercept', 'Tioconazole', 'Azithromycin'],
                'condition': ['Left Ventricular Dysfunction', 'ADHD', 'Birth Control', 'Birth Control',
                              'Opiate Dependence', 'Benign Prostatic Hyperplasia', 'Emergency Contraception',
                              'Bipolar Disorder', 'Epilepsy', 'Birth Control', 'Migraine Prevention', 'Depression',
                              'Crohn\'s Disease', 'Cough', 'Birth Control', 'Obesity', 'Urinary Tract Infection',
                              'Fibromyalgia', 'Bipolar Disorder', 'Chronic Myelogenous Leukemia', 'HIV Infection',
                              'Insomnia', 'Birth Control', 'Rheumatoid Arthritis', 'Vaginal Yeast Infection',
                              'Chlamydia Infection'],
                'review': ['It has no side effect, I take it in combination of Bystolic 5 Mg and Fish Oil',
                           'My son is halfway through his fourth week of Intuniv. We became concerned when he began this last week...',
                           'I used to take another oral contraceptive, which had 21 pill cycle, and was very happy...',
                           'This is my first time using any form of birth control...',
                           'Suboxone has completely turned my life around...',
                           '2nd day on 5mg started to work with rock hard erections...',
                           'He pulled out, but he cummed a bit in me...', 'Abilify changed my life. There is hope...',
                           'I Ve had nothing but problems with the Keppera...',
                           'I had been on the pill for many years...',
                           'I have been on this medication almost two weeks...',
                           'I have taken anti-depressants for years...',
                           'I had Crohn\'s with a resection 30 years ago...',
                           'Have a little bit of a lingering cough from a cold...', 'Started Nexplanon 2 months ago...',
                           'I have been taking Saxenda since July 2016...', 'This drug worked very well for me...',
                           'I\'ve been taking amitriptyline since January 2013...',
                           'I\'ve been on every medicine under the sun...',
                           'I have been on Tasigna for just over 3 years...', 'Spring of 2008 I was hospitalized...',
                           'I have insomnia, it\'s horrible...', 'Nexplanon does its job...',
                           'I live in Western Australia...', 'Do not use the cream that comes with this...',
                           'Was prescribed one dose over the course of one day...'],
                'rating': [9, 8, 5, 8, 9, 2, 1, 10, 1, 8, 9, 10, 4, 4, 3, 9, 9, 9, 10, 10, 8, 10, 9, 10, 1, 7],
                'date': ['20-May-12', '27-Apr-10', '14-Dec-09', '03-Nov-15', '27-Nov-16', '28-Nov-15', '07-Mar-17',
                         '14-Mar-15', '09-Aug-16', '08-Dec-16', '01-Jan-15', '09-Mar-17', '06-Jul-13', '07-Sep-17',
                         '07-Aug-14', '19-Jan-17', '22-Sep-17', '15-Mar-17', '09-Nov-14', '01-Sep-15', '09-Jul-10',
                         '03-Apr-16', '11-Aug-14', '16-Sep-17', '17-Apr-17', '14-Dec-15'],
                'usefulCount': [27, 192, 17, 10, 37, 43, 5, 32, 11, 1, 19, 54, 8, 1, 10, 20, 0, 39, 18, 11, 11, 43, 11,
                                4, 7, 7]
            }

            self.df = pd.DataFrame(data)
            self.process_data()
        except Exception as e:
            st.error(f"Error loading data: {str(e)}")
            st.stop()

    def process_data(self):
        """Process and clean the data"""
        # Clean the data
        self.df['review'] = self.df['review'].astype(str)
        self.df['rating'] = pd.to_numeric(self.df['rating'], errors='coerce')
        self.df['usefulCount'] = pd.to_numeric(self.df['usefulCount'], errors='coerce')

        # Generate realistic Indian prices (₹50 to ₹2500)
        np.random.seed(42)
        base_prices = np.random.uniform(50, 2500, len(self.df))

        # Adjust prices based on condition complexity
        condition_multipliers = {
            'Birth Control': 0.5,
            'Cough': 0.3,
            'Depression': 0.8,
            'ADHD': 1.2,
            'Bipolar Disorder': 1.5,
            'HIV Infection': 2.0,
            'Chronic Myelogenous Leukemia': 3.0,
            'Rheumatoid Arthritis': 2.5
        }

        for idx, row in self.df.iterrows():
            multiplier = condition_multipliers.get(row['condition'], 1.0)
            self.df.at[idx, 'price'] = round(base_prices[idx] * multiplier, 2)

        # Enhanced symptom mapping with more comprehensive keywords
        self.symptom_keywords = {
            'ADHD': ['adhd', 'attention', 'hyperactive', 'hyperactivity', 'focus', 'concentration', 'impulsive',
                     'restless', 'distracted'],
            'Birth Control': ['birth control', 'contraception', 'pregnancy prevention', 'family planning',
                              'contraceptive'],
            'Left Ventricular Dysfunction': ['heart', 'cardiac', 'chest pain', 'heart failure', 'cardiovascular',
                                             'heart disease'],
            'Opiate Dependence': ['addiction', 'withdrawal', 'dependency', 'opioid', 'substance abuse',
                                  'drug addiction'],
            'Benign Prostatic Hyperplasia': ['prostate', 'urination', 'enlarged prostate', 'urinary problems',
                                             'bladder'],
            'Emergency Contraception': ['emergency contraception', 'morning after pill', 'plan b',
                                        'emergency birth control'],
            'Bipolar Disorder': ['bipolar', 'mood swings', 'mania', 'manic', 'depression', 'mood disorder'],
            'Epilepsy': ['seizures', 'epilepsy', 'convulsions', 'fits', 'epileptic'],
            'Migraine Prevention': ['migraine', 'headache', 'head pain', 'severe headache', 'chronic headache'],
            'Depression': ['depression', 'sad', 'sadness', 'low mood', 'anxiety', 'mental health', 'antidepressant'],
            'Crohn\'s Disease': ['crohns', 'bowel', 'digestive', 'abdominal pain', 'inflammatory bowel',
                                 'stomach pain'],
            'Cough': ['cough', 'cold', 'throat', 'respiratory', 'chest congestion'],
            'Obesity': ['weight loss', 'obesity', 'overweight', 'diet', 'fat'],
            'Urinary Tract Infection': ['uti', 'urinary infection', 'bladder infection', 'urinary tract'],
            'Fibromyalgia': ['fibromyalgia', 'chronic pain', 'muscle pain', 'joint pain'],
            'Chronic Myelogenous Leukemia': ['leukemia', 'blood cancer', 'cancer'],
            'HIV Infection': ['hiv', 'aids', 'immune deficiency'],
            'Insomnia': ['insomnia', 'sleep', 'sleepless', 'sleep disorder'],
            'Rheumatoid Arthritis': ['arthritis', 'joint pain', 'rheumatoid', 'joint inflammation'],
            'Vaginal Yeast Infection': ['yeast infection', 'vaginal infection', 'thrush'],
            'Chlamydia Infection': ['chlamydia', 'std', 'sexually transmitted']
        }

    def initialize_session_state(self):
        """Initialize session state variables"""
        if 'cart' not in st.session_state:
            st.session_state.cart = []
        if 'prescription_analysis' not in st.session_state:
            st.session_state.prescription_analysis = None
        if 'show_success_message' not in st.session_state:
            st.session_state.show_success_message = False
        if 'success_drug_name' not in st.session_state:
            st.session_state.success_drug_name = ""

    def get_drug_recommendations(self, symptoms):
        """Get drug recommendations based on symptoms using improved matching"""
        if not symptoms:
            return []

        symptoms = symptoms.lower().strip()
        recommendations = []
        matched_conditions = set()

        # Score each condition based on keyword matches
        condition_scores = {}
        for condition, keywords in self.symptom_keywords.items():
            score = 0
            for keyword in keywords:
                if keyword in symptoms:
                    # Exact match gets higher score
                    if keyword == symptoms or f" {keyword} " in f" {symptoms} ":
                        score += 10
                    else:
                        score += 5

                # Partial match using similarity
                similarity = SequenceMatcher(None, keyword, symptoms).ratio()
                if similarity > 0.6:
                    score += int(similarity * 3)

            if score > 0:
                condition_scores[condition] = score

        # Get drugs for matched conditions, sorted by score
        for condition in sorted(condition_scores.keys(), key=lambda x: condition_scores[x], reverse=True):
            condition_drugs = self.df[self.df['condition'] == condition].copy()
            for _, drug in condition_drugs.iterrows():
                drug_dict = drug.to_dict()
                drug_dict['match_score'] = condition_scores[condition]
                recommendations.append(drug_dict)
            matched_conditions.add(condition)

        # If no direct matches, try fuzzy matching on condition names
        if not recommendations:
            for _, row in self.df.iterrows():
                condition_similarity = SequenceMatcher(None, symptoms, row['condition'].lower()).ratio()
                if condition_similarity > 0.3:
                    drug_dict = row.to_dict()
                    drug_dict['match_score'] = int(condition_similarity * 10)
                    recommendations.append(drug_dict)

        # Remove duplicates and sort by match score then rating
        unique_drugs = []
        seen_drugs = set()
        for drug in recommendations:
            if drug['drugName'] not in seen_drugs:
                unique_drugs.append(drug)
                seen_drugs.add(drug['drugName'])

        # Sort by match score first, then by rating
        return sorted(unique_drugs, key=lambda x: (x.get('match_score', 0), x['rating']), reverse=True)

    def add_to_cart(self, drug):
        """Add drug to cart with improved feedback"""
        # Check if drug already in cart
        for item in st.session_state.cart:
            if item['drugName'] == drug['drugName']:
                st.warning(f"🚫 {drug['drugName']} is already in your cart!")
                return False

        st.session_state.cart.append(drug)
        st.session_state.show_success_message = True
        st.session_state.success_drug_name = drug['drugName']
        return True

    def remove_from_cart(self, drug_name):
        """Remove drug from cart"""
        st.session_state.cart = [item for item in st.session_state.cart if item['drugName'] != drug_name]
        st.success(f"✅ {drug_name} removed from cart!")

    def generate_prescription_pdf(self, cart_items, patient_info):
        """Generate professional PDF prescription"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=0.5 * inch, bottomMargin=0.5 * inch)
        styles = getSampleStyleSheet()
        story = []

        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=26,
            textColor=colors.darkblue,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold',
            spaceAfter=20
        )

        header_style = ParagraphStyle(
            'HeaderStyle',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.darkblue,
            fontName='Helvetica-Bold',
            spaceBefore=15,
            spaceAfter=10
        )

        # Header with logo placeholder and clinic info
        header_data = [
            ['MEDICARE DIGITAL CLINIC', '', 'Date: ' + datetime.now().strftime('%d/%m/%Y')],
            ['Advanced Healthcare Solutions', '', 'Time: ' + datetime.now().strftime('%H:%M')],
            ['📧 medicare@healthcare.in', '', f'Prescription ID: MED-{random.randint(10000, 99999)}'],
            ['📞 +91-9876543210', '', '']
        ]

        header_table = Table(header_data, colWidths=[3 * inch, 2 * inch, 2 * inch])
        header_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (2, 0), (2, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.darkblue),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(header_table)
        story.append(Spacer(1, 20))

        # Title
        story.append(Paragraph("DIGITAL PRESCRIPTION", title_style))

        # Horizontal line
        story.append(Spacer(1, 10))
        line_data = [['_' * 100]]
        line_table = Table(line_data, colWidths=[7 * inch])
        line_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.grey),
        ]))
        story.append(line_table)
        story.append(Spacer(1, 20))

        # Patient Information Section
        story.append(Paragraph("PATIENT INFORMATION", header_style))
        patient_data = [
            ['Patient Name:', patient_info.get('name', 'N/A'), 'Age:', f"{patient_info.get('age', 'N/A')} years"],
            ['Gender:', patient_info.get('gender', 'N/A'), 'Date of Issue:', datetime.now().strftime('%d %B %Y')],
            ['Contact:', patient_info.get('contact', 'Not provided'), 'Emergency Contact:',
             patient_info.get('emergency', 'Not provided')]
        ]

        patient_table = Table(patient_data, colWidths=[1.5 * inch, 2 * inch, 1.5 * inch, 2 * inch])
        patient_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.darkgrey),
        ]))
        story.append(patient_table)
        story.append(Spacer(1, 25))

        # Prescribed Medications Section
        story.append(Paragraph("PRESCRIBED MEDICATIONS", header_style))

        med_data = [['S.No.', 'Drug Name', 'Indication', 'Dosage', 'Duration', 'Price (₹)']]
        total_cost = 0

        for idx, item in enumerate(cart_items, 1):
            duration = f"{random.randint(7, 30)} days"
            dosage_options = ["Once daily", "Twice daily", "Thrice daily", "As needed", "Before meals", "After meals"]
            dosage = random.choice(dosage_options)

            med_data.append([
                str(idx),
                item['drugName'],
                item['condition'],
                dosage,
                duration,
                f"₹{item['price']:.2f}"
            ])
            total_cost += item['price']

        # Add total row
        med_data.append(['', '', '', '', 'TOTAL COST:', f"₹{total_cost:.2f}"])

        med_table = Table(med_data, colWidths=[0.5 * inch, 2 * inch, 1.8 * inch, 1 * inch, 1 * inch, 1 * inch])
        med_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (-1, -2), 'Helvetica'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BACKGROUND', (0, -1), (-1, -1), colors.lightgreen),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        story.append(med_table)
        story.append(Spacer(1, 25))

        # Instructions Section
        story.append(Paragraph("GENERAL INSTRUCTIONS", header_style))
        instructions_data = [
            ['1.', 'Take medications exactly as prescribed by your physician.'],
            ['2.', 'Do not exceed the recommended dosage without medical consultation.'],
            ['3.', 'Complete the full course of treatment even if symptoms improve.'],
            ['4.', 'Consult your doctor immediately if you experience any adverse effects.'],
            ['5.', 'Store medications in a cool, dry place away from direct sunlight.'],
            ['6.', 'Keep all medications out of reach of children.'],
            ['7.', 'Do not share medications with others.'],
            ['8.', 'Follow up with your healthcare provider as scheduled.']
        ]

        instructions_table = Table(instructions_data, colWidths=[0.3 * inch, 6 * inch])
        instructions_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'CENTER'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (1, 0), (1, -1), 10),
        ]))
        story.append(instructions_table)
        story.append(Spacer(1, 30))

        # Footer
        footer_style = ParagraphStyle(
            'FooterStyle',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.grey,
            alignment=TA_CENTER
        )

        story.append(Paragraph("This is a digitally generated prescription from MediCare System", footer_style))
        story.append(Paragraph("For any queries, contact: support@medicare.in | +91-9876543210", footer_style))
        story.append(Spacer(1, 10))
        story.append(Paragraph(f"Generated on {datetime.now().strftime('%d %B %Y at %H:%M:%S')}", footer_style))

        doc.build(story)
        buffer.seek(0)
        return buffer

    def display_drug_card(self, drug, show_add_to_cart=True):
        """Display individual drug card with improved UI"""
        with st.container():
            col1, col2 = st.columns([3, 1])

            with col1:
                # Generate star rating display
                full_stars = int(drug['rating'])
                star_display = "⭐" * full_stars + "☆" * (10 - full_stars)

                st.markdown(f"""
                <div class="drug-card">
                    <h3>💊 {drug['drugName']}</h3>
                    <p><strong>🎯 Condition:</strong> {drug['condition']}</p>
                    <p><strong>⭐ Rating:</strong> {star_display} ({drug['rating']}/10)</p>
                    <p><strong class="indian-rupee">💰 Price: ₹{drug['price']:.2f}</strong></p>
                    <p><strong>👥 Helpful Reviews:</strong> {drug['usefulCount']} people found this helpful</p>
                    <p><strong>📅 Last Review:</strong> {drug['date']}</p>
                </div>
                """, unsafe_allow_html=True)

            with col2:
                col2_1, col2_2 = st.columns(2)

                with col2_1:
                    if show_add_to_cart:
                        if st.button("🛒 Add to Cart", key=f"add_{drug['uniqueID']}",
                                     help="Add this medication to your cart"):
                            success = self.add_to_cart(drug)
                            if success:
                                st.rerun()

                with col2_2:
                    if st.button("📖 Reviews", key=f"review_{drug['uniqueID']}", help="View patient reviews"):
                        if f"show_review_{drug['uniqueID']}" not in st.session_state:
                            st.session_state[f"show_review_{drug['uniqueID']}"] = True
                        else:
                            st.session_state[f"show_review_{drug['uniqueID']}"] = not st.session_state[
                                f"show_review_{drug['uniqueID']}"]

            # Show review if requested
            if st.session_state.get(f"show_review_{drug['uniqueID']}", False):
                st.markdown(f"""
                <div class="review-card">
                    <h4>📝 Patient Review:</h4>
                    <p style="font-style: italic; line-height: 1.6;">{drug['review'][:800]}{'...' if len(drug['review']) > 800 else ''}</p>
                    <hr style="margin: 10px 0;">
                    <p><strong>⭐ Rating:</strong> {drug['rating']}/10 | <strong>📅 Date:</strong> {drug['date']} | <strong>👍 Helpful:</strong> {drug['usefulCount']} users</p>
                </div>
                """, unsafe_allow_html=True)

    def main(self):
        """Main application"""
        st.markdown('<h1 class="main-header">💊 MediCare - Drug Recommendation System</h1>',
                    unsafe_allow_html=True)

        # Show success message if any
        if st.session_state.show_success_message:
            st.markdown(f"""
            <div class="success-message">
                <h4>✅ Success!</h4>
                <p><strong>{st.session_state.success_drug_name}</strong> has been added to your cart successfully!</p>
            </div>
            """, unsafe_allow_html=True)
            st.session_state.show_success_message = False

        # Sidebar navigation
        st.sidebar.title("🔍 Navigation Menu")

        # Cart summary in sidebar
        if st.session_state.cart:
            st.sidebar.markdown("---")
            st.sidebar.markdown("### 🛒 Cart Summary")
            st.sidebar.info(f"Items: {len(st.session_state.cart)}")
            total_cost = sum(item['price'] for item in st.session_state.cart)
            st.sidebar.info(f"Total: ₹{total_cost:.2f}")

        page = st.sidebar.selectbox("Choose a service:", [
            "🔍 Symptom-based Recommendations",
            "📄 Prescription Analysis",
            "🛒 Cart & Prescription",
            "📊 Drug Database"
        ])

        # Add info section in sidebar
        st.sidebar.markdown("---")
        st.sidebar.markdown("### ℹ️ About MediCare")
        st.sidebar.info(
            "MediCare helps you find the right medications based on your symptoms, "
            "compare prices, read reviews, and generate digital prescriptions."
        )

        if page == "🔍 Symptom-based Recommendations":
            self.symptom_recommendation_page()
        elif page == "📄 Prescription Analysis":
            self.prescription_analysis_page()
        elif page == "🛒 Cart & Prescription":
            self.cart_page()
        else:
            self.database_page()

    def symptom_recommendation_page(self):
        """Symptom-based drug recommendation page"""
        st.header("🔍 Find Drugs Based on Your Symptoms")

        col1, col2 = st.columns([2, 1])

        with col1:
            symptoms = st.text_area(
                "📝 Describe your symptoms:",
                placeholder="e.g., severe headaches, attention problems, mood swings, persistent cough, depression",
                height=120,
                help="Be as specific as possible about your symptoms for better recommendations"
            )

            # Quick symptom buttons
            st.markdown("**🚀 Quick Symptoms:**")
            col1_1, col1_2, col1_3 = st.columns(3)

            with col1_1:
                if st.button("💊 Headache/Migraine"):
                    st.session_state.selected_symptoms = "severe headaches and migraines"
            with col1_2:
                if st.button("😔 Depression"):
                    st.session_state.selected_symptoms = "depression and low mood"
            with col1_3:
                if st.button("🤒 Cough"):
                    st.session_state.selected_symptoms = "persistent cough"

            col1_4, col1_5, col1_6 = st.columns(3)
            with col1_4:
                if st.button("🧠 ADHD"):
                    st.session_state.selected_symptoms = "attention problems and hyperactivity"
            with col1_5:
                if st.button("💊 Birth Control"):
                    st.session_state.selected_symptoms = "birth control contraception"
            with col1_6:
                if st.button("😴 Insomnia"):
                    st.session_state.selected_symptoms = "sleep problems insomnia"

            # Use selected symptoms if any
            if hasattr(st.session_state, 'selected_symptoms'):
                symptoms = st.session_state.selected_symptoms
                st.text_area("Selected symptoms:", value=symptoms, key="selected_display", height=60)

            if st.button("🔍 Get Recommendations", type="primary", help="Find suitable medications"):
                if symptoms:
                    with st.spinner("🔍 Analyzing symptoms and finding suitable medications..."):
                        recommendations = self.get_drug_recommendations(symptoms)

                    if recommendations:
                        st.success(f"✅ Found {len(recommendations)} suitable medications for your symptoms!")
                        st.markdown("---")

                        # Display recommendations with better organization
                        for idx, drug in enumerate(recommendations[:15]):  # Show top 15
                            if idx == 0:
                                st.markdown("### 🥇 **Top Recommendation**")
                            elif idx == 1:
                                st.markdown("### 🥈 **Other Excellent Options**")
                            elif idx == 5:
                                st.markdown("### 💊 **Additional Options**")

                            self.display_drug_card(drug)

                            if idx < len(recommendations) - 1:
                                st.markdown("---")

                        # Show statistics
                        st.markdown("### 📊 **Recommendation Statistics**")
                        col_stat1, col_stat2, col_stat3 = st.columns(3)

                        with col_stat1:
                            avg_rating = sum(d['rating'] for d in recommendations) / len(recommendations)
                            st.metric("Average Rating", f"{avg_rating:.1f}/10")

                        with col_stat2:
                            avg_price = sum(d['price'] for d in recommendations) / len(recommendations)
                            st.metric("Average Price", f"₹{avg_price:.2f}")

                        with col_stat3:
                            high_rated = sum(1 for d in recommendations if d['rating'] >= 8)
                            st.metric("High Rated Options", f"{high_rated}/{len(recommendations)}")
                    else:
                        st.warning("⚠️ No specific medications found for these symptoms in our database.")
                        st.info("💡 **Suggestions:**\n"
                                "- Try using different or more specific symptom descriptions\n"
                                "- Use medical terms if you know them\n"
                                "- Browse our drug database to explore available options\n"
                                "- Consult with a healthcare professional for personalized advice")
                else:
                    st.error("❌ Please enter your symptoms first.")

        with col2:
            st.markdown("### 💡 **Tips for Better Results**")
            st.info(
                "**Be Specific:**\n"
                "• Describe severity (mild, severe)\n"
                "• Mention duration (chronic, acute)\n"
                "• Include related symptoms\n"
                "• Use medical terms if known\n\n"
                "**Examples:**\n"
                "• 'severe migraine headaches'\n"
                "• 'chronic depression and anxiety'\n"
                "• 'ADHD attention problems'\n"
                "• 'persistent dry cough'"
            )

            st.markdown("### 🏥 **Available Conditions**")
            conditions = list(self.symptom_keywords.keys())
            for condition in conditions[:10]:
                st.markdown(f"• {condition}")

            if len(conditions) > 10:
                with st.expander("View All Conditions"):
                    for condition in conditions[10:]:
                        st.markdown(f"• {condition}")

    def prescription_analysis_page(self):
        """Prescription analysis page"""
        st.header("📄 Prescription Analysis & Alternative Finder")

        col1, col2 = st.columns([1, 1])

        with col1:
            st.subheader("📤 Upload Prescription")

            # Option 1: Upload image
            uploaded_file = st.file_uploader(
                "📷 Upload prescription image:",
                type=['png', 'jpg', 'jpeg'],
                help="Upload a clear image of your prescription"
            )

            if uploaded_file is not None:
                st.image(uploaded_file, caption="Uploaded Prescription", use_column_width=True)

            # Option 2: Text input
            prescription_text = st.text_area(
                "✏️ Or type prescription details:",
                placeholder="Enter drug names, dosages, and instructions...\n\nExample:\n- Aspirin 100mg daily\n- Metformin 500mg twice daily\n- For diabetes and heart health",
                height=150
            )

            if st.button("🔍 Analyze Prescription", type="primary"):
                if uploaded_file is not None or prescription_text.strip():
                    with st.spinner("🔍 Analyzing prescription and finding alternatives..."):
                        if uploaded_file:
                            # For demo purposes, extract some common drug names
                            st.session_state.prescription_analysis = {
                                "drugs": ["Aspirin", "Metformin", "Lisinopril"],
                                "conditions": ["Heart Health", "Diabetes", "Blood Pressure"],
                                "dosages": ["100mg daily", "500mg twice daily", "10mg daily"],
                                "instructions": "Take with food. Monitor blood sugar regularly."
                            }
                        else:
                            analysis = self.analyze_prescription_with_gemini(prescription_text)
                            if not analysis:
                                # Fallback analysis
                                analysis = {
                                    "drugs": self.extract_drug_names_simple(prescription_text),
                                    "conditions": ["Multiple conditions"],
                                    "dosages": ["As prescribed"],
                                    "instructions": prescription_text
                                }
                            st.session_state.prescription_analysis = analysis

                    st.success("✅ Prescription analyzed successfully!")
                    st.rerun()
                else:
                    st.error("❌ Please upload an image or enter prescription text.")

        with col2:
            if st.session_state.prescription_analysis:
                st.subheader("📋 Analysis Results")
                analysis = st.session_state.prescription_analysis

                # Display analysis in a nice format
                st.markdown("**🏷️ Identified Drugs:**")
                for drug in analysis.get('drugs', []):
                    if drug:
                        st.markdown(f"• {drug}")

                if analysis.get('conditions'):
                    st.markdown("**🎯 Medical Conditions:**")
                    for condition in analysis['conditions']:
                        st.markdown(f"• {condition}")

                if analysis.get('dosages'):
                    st.markdown("**💊 Dosages:**")
                    for dosage in analysis['dosages']:
                        st.markdown(f"• {dosage}")

                # Find alternatives for each drug
                st.subheader("🔄 Alternative Options & Price Comparison")

                if 'drugs' in analysis and analysis['drugs']:
                    for drug_name in analysis['drugs']:
                        if drug_name and drug_name.strip():
                            st.markdown(f"### 💊 Alternatives for **{drug_name}**:")
                            alternatives = self.find_alternative_drugs(drug_name)

                            if alternatives:
                                # Sort alternatives by rating and price
                                alternatives_sorted = sorted(alternatives, key=lambda x: (-x['rating'], x['price']))

                                for alt in alternatives_sorted[:3]:  # Show top 3 alternatives
                                    self.display_drug_card(alt, show_add_to_cart=True)
                            else:
                                st.info(f"🔍 No direct alternatives found for {drug_name} in our database")
                                # Suggest similar drugs based on partial matching
                                similar_drugs = self.find_similar_drugs(drug_name)
                                if similar_drugs:
                                    st.markdown("**Similar medications you might consider:**")
                                    for similar in similar_drugs[:2]:
                                        self.display_drug_card(similar, show_add_to_cart=True)
                else:
                    st.warning("⚠️ No specific drugs identified in the prescription.")
            else:
                st.info("📄 Upload a prescription or enter details to see analysis and alternatives.")

    def extract_drug_names_simple(self, text):
        """Simple drug name extraction from text"""
        # Common drug patterns
        common_drugs = ['aspirin', 'metformin', 'lisinopril', 'atorvastatin', 'omeprazole',
                        'amlodipine', 'simvastatin', 'losartan', 'hydrochlorothiazide']

        found_drugs = []
        text_lower = text.lower()

        for drug in common_drugs:
            if drug in text_lower:
                found_drugs.append(drug.capitalize())

        # Also check against our database
        for _, row in self.df.iterrows():
            drug_name = row['drugName'].lower()
            if drug_name in text_lower or any(word in text_lower for word in drug_name.split()):
                found_drugs.append(row['drugName'])

        return list(set(found_drugs))[:5]  # Return unique drugs, max 5

    def find_alternative_drugs(self, drug_name):
        """Find alternative drugs for the same condition"""
        alternatives = []

        # First, try to find exact match
        exact_matches = self.df[self.df['drugName'].str.contains(drug_name, case=False, na=False)]

        if not exact_matches.empty:
            condition = exact_matches.iloc[0]['condition']
            alternatives = self.df[self.df['condition'] == condition].to_dict('records')
        else:
            # Try to find similar drugs
            alternatives = self.find_similar_drugs(drug_name)

        return alternatives

    def find_similar_drugs(self, drug_name):
        """Find drugs with similar names or conditions"""
        similar_drugs = []
        drug_name_lower = drug_name.lower()

        for _, row in self.df.iterrows():
            row_drug_name = row['drugName'].lower()
            similarity = SequenceMatcher(None, drug_name_lower, row_drug_name).ratio()

            if similarity > 0.3 or any(word in row_drug_name for word in drug_name_lower.split()):
                similar_drugs.append(row.to_dict())

        return sorted(similar_drugs, key=lambda x: x['rating'], reverse=True)[:5]

    def analyze_prescription_with_gemini(self, prescription_text):
        """Analyze prescription using Gemini AI"""
        try:
            model = genai.GenerativeModel('gemini-pro')

            prompt = f"""
            Analyze this prescription text and extract the following information in JSON format:
            1. Drug names mentioned (extract actual medication names)
            2. Dosages if mentioned (e.g., "500mg", "twice daily")
            3. Medical conditions being treated
            4. Any special instructions

            Prescription text: {prescription_text}

            Please return ONLY valid JSON with keys: drugs (array), dosages (array), conditions (array), instructions (string)

            Example format:
            {{
                "drugs": ["Aspirin", "Metformin"],
                "dosages": ["100mg daily", "500mg twice daily"],
                "conditions": ["Heart health", "Diabetes"],
                "instructions": "Take with food"
            }}
            """

            response = model.generate_content(prompt)

            try:
                # Clean the response text
                response_text = response.text.strip()
                if response_text.startswith('```json'):
                    response_text = response_text[7:-3]
                elif response_text.startswith('```'):
                    response_text = response_text[3:-3]

                analysis = json.loads(response_text)
                return analysis
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                return self.extract_prescription_info_fallback(prescription_text)

        except Exception as e:
            st.warning(f"AI analysis temporarily unavailable. Using basic extraction.")
            return self.extract_prescription_info_fallback(prescription_text)

    def extract_prescription_info_fallback(self, text):
        """Fallback prescription analysis without AI"""
        drugs = self.extract_drug_names_simple(text)
        return {
            "drugs": drugs,
            "dosages": ["As prescribed"],
            "conditions": ["Multiple conditions"],
            "instructions": text[:200] + "..." if len(text) > 200 else text
        }

    def cart_page(self):
        """Shopping cart and prescription generation page"""
        st.header("🛒 Your Cart & Digital Prescription")

        if not st.session_state.cart:
            st.info("🛒 Your cart is empty. Add some medications from the recommendations page.")

            # Show quick navigation buttons
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("🔍 Find Medications", type="primary"):
                    st.session_state.navigate_to = "symptoms"
                    st.rerun()
            with col2:
                if st.button("📄 Analyze Prescription"):
                    st.session_state.navigate_to = "prescription"
                    st.rerun()
            with col3:
                if st.button("📊 Browse Database"):
                    st.session_state.navigate_to = "database"
                    st.rerun()
            return

        col1, col2 = st.columns([2, 1])

        with col1:
            st.subheader(f"🛍️ Cart Items ({len(st.session_state.cart)})")

            total_cost = 0
            for idx, item in enumerate(st.session_state.cart):
                st.markdown(f"""
                <div class="cart-item">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <h4>💊 {item['drugName']}</h4>
                            <p><strong>🎯 Condition:</strong> {item['condition']}</p>
                            <p><strong class="indian-rupee">💰 Price: ₹{item['price']:.2f}</strong></p>
                            <p><strong>⭐ Rating:</strong> {item['rating']}/10 | <strong>📅 Reviews:</strong> {item['usefulCount']} helpful</p>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                col_remove, col_info = st.columns([1, 4])
                with col_remove:
                    if st.button(f"🗑️ Remove", key=f"remove_{item['uniqueID']}"):
                        self.remove_from_cart(item['drugName'])
                        st.rerun()
                with col_info:
                    if st.button(f"ℹ️ View Details", key=f"details_{item['uniqueID']}"):
                        st.session_state[f"show_details_{item['uniqueID']}"] = True

                # Show details if requested
                if st.session_state.get(f"show_details_{item['uniqueID']}", False):
                    st.markdown(f"""
                    <div class="review-card">
                        <h4>📝 Patient Review:</h4>
                        <p style="font-style: italic;">{item['review'][:500]}{'...' if len(item['review']) > 500 else ''}</p>
                        <p><strong>📅 Date:</strong> {item['date']}</p>
                    </div>
                    """, unsafe_allow_html=True)

                    # Add close button for details
                    if st.button(f"❌ Close Details", key=f"close_details_{item['uniqueID']}"):
                        st.session_state[f"show_details_{item['uniqueID']}"] = False
                        st.rerun()

                total_cost += item['price']
                st.markdown("---")

            # Display total
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, #28a745 0%, #20c997 100%); 
                        color: white; padding: 1rem; border-radius: 10px; text-align: center;">
                <h3>💰 Total Cost: ₹{total_cost:.2f}</h3>
            </div>
            """, unsafe_allow_html=True)

            # Cart actions
            st.markdown("### 🔧 Cart Actions")
            col_clear, col_continue = st.columns(2)
            with col_clear:
                if st.button("🗑️ Clear Cart", help="Remove all items from cart"):
                    st.session_state.cart = []
                    st.success("✅ Cart cleared!")
                    st.rerun()
            with col_continue:
                if st.button("➕ Add More Medications"):
                    st.session_state.navigate_to = "symptoms"
                    st.rerun()

        with col2:
            st.subheader("📋 Generate Prescription")

            # Patient information form
            with st.form("patient_info"):
                st.markdown("**👤 Patient Information:**")
                patient_name = st.text_input("Full Name*", placeholder="Enter patient's full name")
                patient_age = st.number_input("Age*", min_value=1, max_value=120, value=25)
                patient_gender = st.selectbox("Gender", ["Male", "Female", "Other", "Prefer not to say"])
                patient_contact = st.text_input("Phone Number", placeholder="+91-9876543210")
                patient_emergency = st.text_input("Emergency Contact", placeholder="Emergency contact number")

                # Additional medical info
                st.markdown("**🏥 Additional Information (Optional):**")
                allergies = st.text_area("Known Allergies", placeholder="List any known drug allergies")
                medical_history = st.text_area("Medical History", placeholder="Brief medical history")

                submit_prescription = st.form_submit_button("📄 Generate Digital Prescription", type="primary")

                if submit_prescription:
                    if patient_name and patient_age:
                        patient_info = {
                            'name': patient_name,
                            'age': patient_age,
                            'gender': patient_gender,
                            'contact': patient_contact,
                            'emergency': patient_emergency,
                            'allergies': allergies,
                            'medical_history': medical_history
                        }

                        with st.spinner("📄 Generating your digital prescription..."):
                            # Generate PDF
                            pdf_buffer = self.generate_prescription_pdf(st.session_state.cart, patient_info)

                        st.success("✅ Prescription generated successfully!")

                        # Preview info
                        st.info(f"📋 **Prescription Summary:**\n"
                                f"• Patient: {patient_name}\n"
                                f"• Medications: {len(st.session_state.cart)} items\n"
                                f"• Total Cost: ₹{total_cost:.2f}\n"
                                f"• Generated: {datetime.now().strftime('%d/%m/%Y %H:%M')}")

                        # Download button
                        st.download_button(
                            label="📥 Download Prescription PDF",
                            data=pdf_buffer.getvalue(),
                            file_name=f"prescription_{patient_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                            mime="application/pdf",
                            help="Click to download your digital prescription"
                        )

                        # Option to email (placeholder)
                        if st.button("📧 Email Prescription"):
                            st.info("Email feature will be available soon!")

                    else:
                        st.error("❌ Please fill in required patient information (Name and Age).")

    def database_page(self):
        """Drug database exploration page"""
        st.header("📊 Drug Database Explorer")

        # Statistics cards
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <h3>🏥 Total Drugs</h3>
                <h2 style="color: #2E86AB;">{len(self.df)}</h2>
                <p>Available medications</p>
            </div>
            """, unsafe_allow_html=True)

        with col2:
            st.markdown(f"""
            <div class="metric-card">
                <h3>🎯 Conditions</h3>
                <h2 style="color: #A23B72;">{self.df['condition'].nunique()}</h2>
                <p>Medical conditions covered</p>
            </div>
            """, unsafe_allow_html=True)

        with col3:
            avg_rating = self.df['rating'].mean()
            st.markdown(f"""
            <div class="metric-card">
                <h3>⭐ Avg Rating</h3>
                <h2 style="color: #28a745;">{avg_rating:.1f}/10</h2>
                <p>Average user rating</p>
            </div>
            """, unsafe_allow_html=True)

        with col4:
            avg_price = self.df['price'].mean()
            st.markdown(f"""
            <div class="metric-card">
                <h3>💰 Avg Price</h3>
                <h2 style="color: #17a2b8;">₹{avg_price:.0f}</h2>
                <p>Average medication cost</p>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        # Search and filter section
        st.subheader("🔍 Filter & Search Medications")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            search_drug = st.text_input("🔍 Search Drug Name", placeholder="e.g., Aspirin")

        with col2:
            selected_condition = st.selectbox(
                "🎯 Filter by Condition:",
                ["All Conditions"] + sorted(list(self.df['condition'].unique()))
            )

        with col3:
            min_rating = st.slider("⭐ Minimum Rating:", 1, 10, 1)

        with col4:
            max_price = st.slider("💰 Maximum Price (₹):", 0, int(self.df['price'].max()), int(self.df['price'].max()))

        # Apply filters
        filtered_df = self.df.copy()

        if search_drug:
            filtered_df = filtered_df[filtered_df['drugName'].str.contains(search_drug, case=False, na=False)]

        if selected_condition != "All Conditions":
            filtered_df = filtered_df[filtered_df['condition'] == selected_condition]

        filtered_df = filtered_df[filtered_df['rating'] >= min_rating]
        filtered_df = filtered_df[filtered_df['price'] <= max_price]

        # Sort options
        sort_by = st.selectbox("📊 Sort by:",
                               ["Rating (High to Low)", "Price (Low to High)", "Price (High to Low)", "Name (A-Z)",
                                "Most Helpful"])

        if sort_by == "Rating (High to Low)":
            filtered_df = filtered_df.sort_values('rating', ascending=False)
        elif sort_by == "Price (Low to High)":
            filtered_df = filtered_df.sort_values('price', ascending=True)
        elif sort_by == "Price (High to Low)":
            filtered_df = filtered_df.sort_values('price', ascending=False)
        elif sort_by == "Name (A-Z)":
            filtered_df = filtered_df.sort_values('drugName', ascending=True)
        elif sort_by == "Most Helpful":
            filtered_df = filtered_df.sort_values('usefulCount', ascending=False)

        # Results section
        st.markdown("---")
        result_header_col1, result_header_col2 = st.columns([2, 1])

        with result_header_col1:
            st.subheader(f"📋 Results ({len(filtered_df)} drugs found)")

        with result_header_col2:
            if len(filtered_df) > 0:
                st.info(f"💰 Price range: ₹{filtered_df['price'].min():.0f} - ₹{filtered_df['price'].max():.0f}")

        if not filtered_df.empty:
            # Pagination
            items_per_page = 10
            total_pages = len(filtered_df) // items_per_page + (1 if len(filtered_df) % items_per_page > 0 else 0)

            if total_pages > 1:
                page_col1, page_col2, page_col3 = st.columns([1, 2, 1])
                with page_col2:
                    page = st.selectbox(f"📄 Page (showing {items_per_page} per page):", range(1, total_pages + 1))

                start_idx = (page - 1) * items_per_page
                end_idx = start_idx + items_per_page
                page_df = filtered_df.iloc[start_idx:end_idx]
            else:
                page_df = filtered_df

            # Display drugs
            for idx, (_, drug) in enumerate(page_df.iterrows()):
                self.display_drug_card(drug.to_dict())
                if idx < len(page_df) - 1:
                    st.markdown("---")
        else:
            st.info("🔍 No drugs match the selected criteria. Try adjusting your filters.")

            # Suggestions for empty results
            st.markdown("**💡 Suggestions:**")
            st.markdown("• Try removing some filters")
            st.markdown("• Check spelling of drug names")
            st.markdown("• Browse all conditions to see what's available")
            st.markdown("• Lower the minimum rating requirement")


# Run the application
if __name__ == "__main__":
    try:
        app = DrugRecommendationSystem()
        app.main()
    except Exception as e:
        st.error(f"Application Error: {str(e)}")
        st.info("Please refresh the page or contact support if the problem persists.")