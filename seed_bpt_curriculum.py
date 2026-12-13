"""
Complete BPT (Bachelor of Physiotherapy) Curriculum & Practicals Seeder.
Idempotent: safely checks existing records without overwriting or deleting
any existing Smart Education CS/IT courses, users, exams, or data.
Uses 100% oEmbed-verified YouTube videos from services/bpt_video_catalog.json.
"""

import json
import os
import re
from models import (
    db,
    BptAcademicYear,
    BptSemester,
    BptSubject,
    BptUnit,
    BptLesson,
    BptVideoLecture,
    BptPracticalModule,
    BptQuiz,
)
from services.bpt_video_service import BptVideoService


def _slugify(text):
    s = re.sub(r'[^a-zA-Z0-9\s-]', '', text.lower()).strip()
    return re.sub(r'[\s-]+', '-', s)


# ------------------------------------------------------------------------------
# DOMAIN-SPECIFIC CLINICAL KNOWLEDGE TEMPLATES (MCQs, Definitions, Case Banks)
# ------------------------------------------------------------------------------
DOMAIN_BANKS = {
    'anatomy': {
        'definitions': [
            {'term': 'Anatomical Position', 'hindi_term': 'शारीरिक मानक स्थिति', 'definition': 'Body standing erect, facing forward, upper limbs at sides with palms facing anteriorly, feet slightly apart.'},
            {'term': 'Sagittal Plane', 'hindi_term': 'सैजिटल तल (अग्र-पश्च विभाजन)', 'definition': 'Vertical plane dividing the body into left and right halves; flexion and extension occur here.'},
            {'term': 'Brachial Plexus', 'hindi_term': 'बाहु तंत्रिका जाल (C5–T1)', 'definition': 'Network of spinal nerves (C5–T1) supplying motor and sensory innervation to the upper limb.'},
            {'term': 'Synovial Joint', 'hindi_term': 'श्लेष संधि (मुक्त गतिशील जोड़)', 'definition': 'Freely movable diarthrodial joint enclosed by a fibrous capsule, synovial membrane, and articular cartilage.'},
        ],
        'mcqs': [
            ('Which anatomical plane divides the body into anterior (ventral) and posterior (dorsal) portions?', 'Sagittal plane', 'Coronal (Frontal) plane', 'Transverse plane', 'Oblique plane', 'B', 'The coronal/frontal plane runs vertically from side to side, dividing the body into front and back.'),
            ('Root values contributing to the Brachial Plexus are primarily:', 'C1 – C4', 'C5 – T1', 'L1 – L4', 'L4 – S3', 'B', 'The brachial plexus is formed by the ventral rami of spinal nerves C5, C6, C7, C8, and T1.'),
            ('Which rotator cuff muscle initiates the first 0°–15° of shoulder abduction and does NOT attach to the lesser tubercle?', 'Subscapularis', 'Supraspinatus', 'Infraspinatus', 'Teres minor', 'B', 'Supraspinatus initiates the first 15° of abduction and inserts on the superior facet of the greater tubercle.'),
        ]
    },
    'neuroanatomy': {
        'definitions': [
            {'term': 'Corticospinal Tract', 'hindi_term': 'कॉर्टिकोस्पाइनल मार्ग (पिरामिडल पथ)', 'definition': 'Major descending motor pathway mediating voluntary skilled movements; 85–90% fibers decussate at the medullary pyramids.'},
            {'term': 'Circle of Willis', 'hindi_term': 'विलिस का धमनी वृत्त', 'definition': 'Anastomotic arterial ring at the base of the brain providing collateral blood supply between anterior and posterior circulations.'},
            {'term': 'Dermatome', 'hindi_term': 'त्वचा संवेदी क्षेत्र (डर्माटोम)', 'definition': 'Area of skin innervated mainly by sensory fibers of a single dorsal spinal nerve root.'},
        ],
        'mcqs': [
            ('At which anatomical level do the majority of lateral corticospinal tract fibers decussate?', 'Midbrain cerebral peduncles', 'Ventral pons', 'Medullary pyramids', 'Lumbar spinal cord', 'C', 'Approximately 85–90% of corticospinal fibers cross to the contralateral side at the pyramidal decussation in the lower medulla.'),
            ('Which cranial nerve is purely motor and supplies the lateral rectus muscle of the eye?', 'Oculomotor (CN III)', 'Trochlear (CN IV)', 'Abducens (CN VI)', 'Trigeminal (CN V)', 'C', 'CN VI (Abducens) innervates the lateral rectus (LR6) for eye abduction.'),
            ('Which cerebral artery predominantly supplies the medial aspect of the frontal and parietal lobes (lower limb motor cortex)?', 'Middle Cerebral Artery (MCA)', 'Anterior Cerebral Artery (ACA)', 'Posterior Cerebral Artery (PCA)', 'Basilar Artery', 'B', 'ACA occlusion classically causes contralateral lower limb > upper limb weakness and sensory loss.'),
        ]
    },
    'physiology': {
        'definitions': [
            {'term': 'Resting Membrane Potential (RMP)', 'hindi_term': 'विश्राम झिल्ली विभव (-70 mV)', 'definition': 'Electrical potential difference across a resting excitable cell membrane (~ -70 mV in neurons, -90 mV in skeletal muscle).'},
            {'term': 'Sliding Filament Theory', 'hindi_term': 'स्लाइडिंग फिलामेंट सिद्धांत', 'definition': 'Mechanism of muscle contraction where thin actin filaments slide over thick myosin filaments via ATP-driven cross-bridge cycling.'},
            {'term': 'VO2 Max', 'hindi_term': 'अधिकतम ऑक्सीजन ग्रहण क्षमता', 'definition': 'Maximum rate of oxygen consumption measured during incremental exercise; gold-standard index of cardiorespiratory fitness.'},
        ],
        'mcqs': [
            ('Which ion triggers cross-bridge formation by binding directly to Troponin C during skeletal muscle contraction?', 'Sodium (Na+)', 'Potassium (K+)', 'Calcium (Ca2+)', 'Magnesium (Mg2+)', 'C', 'Calcium released from the sarcoplasmic reticulum binds to Troponin C, shifting tropomyosin to expose actin binding sites.'),
            ('Normal cardiac output in a healthy resting adult is approximately:', '1.5 L/min', '5.0 – 5.5 L/min', '12.0 L/min', '20.0 L/min', 'B', 'Cardiac Output = Heart Rate (~72 bpm) x Stroke Volume (~70 mL) ≈ 5 L/min.'),
            ('What is the primary pacemaker of the human heart under normal physiological conditions?', 'AV Node', 'Bundle of His', 'Sinoatrial (SA) Node', 'Purkinje Fibers', 'C', 'The SA node in the right atrium spontaneously depolarizes fastest (60–100 bpm), setting sinus rhythm.'),
        ]
    },
    'biochemistry': {
        'definitions': [
            {'term': 'Glycolysis', 'hindi_term': 'ग्लाइकोलाइसिस (ग्लूकोज अपघटन)', 'definition': 'Cytosolic 10-step metabolic pathway converting glucose into two molecules of pyruvate with net yield of 2 ATP and 2 NADH.'},
            {'term': 'Krebs (TCA) Cycle', 'hindi_term': 'क्रेब्स चक्र (साइट्रिक एसिड चक्र)', 'definition': 'Mitochondrial aerobic pathway oxidizing acetyl-CoA to CO2 while generating NADH, FADH2, and GTP.'},
            {'term': 'Collagen Synthesis', 'hindi_term': 'कोलेजन संश्लेषण (ऊतक मरम्मत प्रोटीन)', 'definition': 'Vitamin C–dependent hydroxylation of proline and lysine required for triple-helix tendon and ligament tensile strength.'},
        ],
        'mcqs': [
            ('Which vitamin acts as an essential cofactor for prolyl and lysyl hydroxylase during collagen maturation in tendon/wound healing?', 'Vitamin A', 'Vitamin C (Ascorbic Acid)', 'Vitamin D', 'Vitamin K', 'B', 'Vitamin C deficiency impairs collagen cross-linking, leading to delayed wound healing and scurvy.'),
            ('The rate-limiting committed step of glycolysis is catalyzed by:', 'Hexokinase', 'Phosphofructokinase-1 (PFK-1)', 'Pyruvate kinase', 'Aldolase', 'B', 'PFK-1 converts fructose-6-phosphate to fructose-1,6-bisphosphate and is allosterically inhibited by high ATP/citrate.'),
            ('Elevated serum Creatine Kinase (CK-MM) is a key clinical biochemical marker for:', 'Acute hepatic cirrhosis', 'Skeletal muscle damage / rhabdomyolysis', 'Renal tubular acidosis', 'Hypothyroidism', 'B', 'CK-MM is predominantly located in skeletal muscle fibers and rises sharply following severe muscle injury or myopathy.'),
        ]
    },
    'biomechanics': {
        'definitions': [
            {'term': 'Concave-Convex Rule', 'hindi_term': 'अवतल-उत्तल संधि गति नियम', 'definition': 'Convex-on-concave glides opposite to bone roll; concave-on-convex glides in the same direction as bone roll.'},
            {'term': 'Third-Class Lever', 'hindi_term': 'तृतीय श्रेणी उत्तोलक (मानव शरीर में सर्वाधिक)', 'definition': 'Effort lies between fulcrum and load (e.g., biceps brachii at elbow), sacrificing mechanical advantage for speed and ROM.'},
            {'term': 'Center of Gravity (COG)', 'hindi_term': 'गुरुत्व केंद्र (S2 कशेरुका के आगे)', 'definition': 'Imaginary point where total body mass acts; in standing anatomical position, lies just anterior to the S2 vertebra.'},
        ],
        'mcqs': [
            ('In the human musculoskeletal system, which class of lever is MOST common and favors speed and wide range of motion?', 'First-class lever', 'Second-class lever', 'Third-class lever', 'Fixed pulley system', 'C', 'Most limb muscles insert close to the joint (fulcrum) relative to distal resistance, forming third-class levers.'),
            ('During standing in anatomical position, the human body Center of Gravity (COG) lies approximately anterior to which landmark?', 'T12 vertebra', 'L2 vertebra', 'S2 vertebra', 'Coccyx', 'C', 'In quiet standing, the COG falls just anterior to the second sacral vertebra (S2).'),
            ('Which arthrokinematic motion describes a single point on one articular surface contacting multiple points on the opposing surface?', 'Roll', 'Glide (Slide)', 'Spin', 'Distraction', 'B', 'Glide (translation) occurs when the same point on the moving surface traces across new points on the stationary surface.'),
        ]
    },
    'exercise_therapy': {
        'definitions': [
            {'term': 'Goniometry', 'hindi_term': 'गोनियोमेट्री (जोड़ का कोण मापना)', 'definition': 'Quantitative measurement of joint angles and active/passive Range of Motion using a calibrated universal goniometer.'},
            {'term': 'Oxford MMT Scale', 'hindi_term': 'ऑक्सफोर्ड मांसपेशी शक्ति पैमाना (0–5)', 'definition': 'Standardized 0 to 5 grading system evaluating voluntary muscle strength against gravity and manual resistance.'},
            {'term': 'PNF Hold-Relax', 'hindi_term': 'पीएनएफ होल्ड-रिलैक्स स्ट्रेचिंग', 'definition': 'Proprioceptive Neuromuscular Facilitation technique utilizing isometric contraction of a tight antagonist followed by passive stretch (autogenic inhibition).'},
        ],
        'mcqs': [
            ('In Oxford Manual Muscle Testing, Grade 2 (Poor) strength means the muscle can complete full ROM:', 'Against gravity with maximal resistance', 'Against gravity with no resistance', 'In a gravity-eliminated (horizontal) plane', 'Palpable flicker only without joint movement', 'C', 'Grade 2 indicates full ROM when gravity is eliminated; Grade 3 is full ROM against gravity.'),
            ('Which PNF diagonal pattern combines shoulder flexion, adduction, and external rotation?', 'D1 Flexion', 'D1 Extension', 'D2 Flexion', 'D2 Extension', 'A', 'Upper extremity D1 Flexion consists of shoulder flexion, adduction, and external rotation (reaching across to opposite ear).'),
            ('Closed Kinetic Chain (CKC) exercises differ from Open Kinetic Chain (OKC) exercises primarily because in CKC:', 'Distal segment moves freely in space', 'Distal segment is fixed against weight-bearing resistance with multi-joint co-contraction', 'Only single-joint isolation occurs', 'Joint compressive forces are eliminated', 'B', 'CKC (e.g., squats, wall push-ups) fixes the distal segment, promoting joint compression and functional co-contraction.'),
        ]
    },
    'electrotherapy': {
        'definitions': [
            {'term': 'Pain Gate Control Theory', 'hindi_term': 'पेन गेट कंट्रोल सिद्धांत', 'definition': 'Melzack & Wall (1965): stimulating large A-beta touch afferents closes the dorsal horn substantia gelatinosa gate to C-fiber pain signals.'},
            {'term': 'Interferential Therapy (IFT)', 'hindi_term': 'इंटरफेरेंशियल थेरेपी (मध्यम आवृत्ति धारा)', 'definition': 'Crossing two medium-frequency (~4000 Hz) currents to produce a deeply penetrating low-frequency beat modulation (0–150 Hz) with minimal skin impedance.'},
            {'term': 'Therapeutic Ultrasound', 'hindi_term': 'चिकित्सीय अल्ट्रासाउंड (1 MHz / 3 MHz)', 'definition': 'High-frequency acoustic vibration producing thermal (continuous mode) or non-thermal cavitation/acoustic streaming (pulsed mode) tissue healing effects.'},
        ],
        'mcqs': [
            ('Which Ultrasound frequency is preferred when treating deep structures like the hip capsule or piriformis (3–5 cm depth)?', '3 MHz', '1 MHz', '10 MHz', '27.12 MHz', 'B', '1 MHz ultrasound penetrates deeper (up to 5 cm) with less superficial absorption; 3 MHz treats superficial tissues (1–2 cm).'),
            ('Conventional High-Frequency TENS uses a typical frequency and pulse duration of:', '2–4 Hz, 250 µs', '80–120 Hz, 50–100 µs', '4000 Hz continuous', '27.12 MHz', 'B', 'Conventional TENS uses high frequency (80–120 Hz) and short pulse duration (50–100 µs) at comfortable tingling intensity to target A-beta fibers.'),
            ('Cryotherapy (cold application) reduces acute post-traumatic edema primarily via:', 'Immediate histamine release', 'Arteriolar vasoconstriction and decreased cellular metabolic demand', 'Increased nerve conduction velocity', 'Vasodilation and collagen softening', 'B', 'Cold induces local vasoconstriction, lowers metabolic oxygen demand (limiting secondary hypoxic injury), and slows nociceptive conduction.'),
        ]
    },
    'orthopaedics': {
        'definitions': [
            {'term': 'Osteoarthritis (OA)', 'hindi_term': 'संधिशोथ (जोड़ के उपास्थि का क्षरण)', 'definition': 'Degenerative joint disease characterized by articular cartilage loss, subchondral sclerosis, and osteophyte formation.'},
            {'term': 'Adhesive Capsulitis', 'hindi_term': 'फ्रोजन शोल्डर (कंधे के कैप्सूल में जकड़न)', 'definition': 'Idiopathic capsular fibrosis causing progressive painful restriction of shoulder ROM in capsular pattern (ER > ABD > IR).'},
            {'term': 'Lachman Test', 'hindi_term': 'लैचमैन परीक्षण (ACL चोट की जाँच)', 'definition': 'Most sensitive physical test for Anterior Cruciate Ligament (ACL) integrity performed at 20°–30° knee flexion.'},
        ],
        'mcqs': [
            ('What is the classic Cyriax capsular pattern of restriction at the glenohumeral joint in Adhesive Capsulitis (Frozen Shoulder)?', 'Flexion > Adduction > IR', 'External Rotation > Abduction > Internal Rotation', 'Internal Rotation > Extension > Flexion', 'Equal loss in all planes', 'B', 'In shoulder capsular restriction, External Rotation is most limited, followed by Abduction, then Internal Rotation.'),
            ('Which clinical sign is classic for a positive Anterior Cruciate Ligament (ACL) tear during the Lachman test?', 'Posterior tibial sag', 'Soft or mushy end-feel with increased anterior tibial translation at 20°–30° knee flexion', 'Medial joint line opening in valgus', 'Clunk on McMurray rotation', 'B', 'Lachman test at 20°–30° knee flexion assesses the ACL; absence of a firm end-point indicates disruption.'),
            ('Colles fracture involves a fracture of the distal radius with:', 'Volar (anterior) displacement', 'Dorsal displacement producing a "dinner-fork" deformity', 'Proximal ulnar shaft fracture with radial head dislocation', 'Base of 5th metatarsal avulsion', 'B', 'Colles fracture results from a FOOSH (fall on outstretched hand), displacing the distal fragment dorsally.'),
        ]
    },
    'neurology': {
        'definitions': [
            {'term': 'Brunnstrom Stages of Recovery', 'hindi_term': 'ब्रनस्ट्रोम रिकवरी चरण (स्ट्रोक के 6 चरण)', 'definition': 'Six-stage motor recovery model post-stroke progressing from flaccidity (Stage 1) through spastic synergies to isolated voluntary control (Stage 6).'},
            {'term': 'Neuroplasticity', 'hindi_term': 'तंत्रिका प्लास्टिसिटी (मस्तिष्क का पुनः अनुकूलन)', 'definition': 'Ability of neural networks to reorganize synaptic connections in response to repetitive, task-specific motor training.'},
            {'term': 'Ashworth Scale (MAS)', 'hindi_term': 'संशोधित एशवर्थ स्केल (स्पैस्टिसिटी माप)', 'definition': 'Clinical scale (0, 1, 1+, 2, 3, 4) quantifying resistance during passive muscle stretching to grade spasticity.'},
        ],
        'mcqs': [
            ('According to Brunnstrom stages of stroke recovery, Stage 1 is characterized by:', 'Voluntary isolated joint movement', 'Maximal spasticity with strong flexion synergy', 'Complete flaccidity with no voluntary or reflex movement', 'Normal coordination', 'C', 'Stage 1 immediately post-stroke shows flaccidity; spasticity and basic limb synergies emerge in Stages 2–3.'),
            ('Constraint-Induced Movement Therapy (CIMT) addresses "learned non-use" after stroke by:', 'Immobilizing the affected upper limb', 'Restraining the unaffected limb while performing intensive task-oriented training of the paretic limb', 'Applying continuous heat to spastic flexors', 'Using passive CPM machines exclusively', 'B', 'CIMT forces active neuroplastic cortical reorganization of the affected upper extremity.'),
            ('Classic motor triad of Parkinson disease includes resting tremor, bradykinesia, and:', 'Flaccid paralysis', 'Cogwheel / lead-pipe rigidity and postural instability', 'Hyperactive Babinski sign', 'Loss of pain sensation in stocking-glove pattern', 'B', 'Nigrostriatal dopamine depletion causes bradykinesia, resting pill-rolling tremor, rigidity, and postural instability.'),
        ]
    },
    'cardiopulmonary': {
        'definitions': [
            {'term': 'Postural Drainage', 'hindi_term': 'पोस्चुरल ड्रेनेज (गुरुत्वाकर्षण द्वारा कफ निकासी)', 'definition': 'Gravity-assisted positioning of specific bronchopulmonary segments to mobilize retained secretions toward central airways.'},
            {'term': 'ACBT', 'hindi_term': 'एक्टिव साइकिल ऑफ ब्रीदिंग टेक्निक', 'definition': 'Airway clearance cycle combining Breathing Control, Thoracic Expansion Exercises, and Forced Expiration Technique (Huffing).'},
            {'term': '6-Minute Walk Test (6MWT)', 'hindi_term': '6-मिनट वॉक टेस्ट (कार्यात्मक क्षमता परीक्षण)', 'definition': 'Submaximal functional exercise test measuring total distance walked in 6 minutes along a flat 30m corridor.'},
        ],
        'mcqs': [
            ('Which phase of the Active Cycle of Breathing Technique (ACBT) prevents dynamic airway collapse while shearing secretions upward?', 'Pursed-lip holding', 'Huffing (Forced Expiration Technique) at controlled lung volumes', 'Vigorous rapid coughing exclusively', 'Inspiratory breath-hold for 20 seconds', 'B', 'Huffing with an open glottis creates lower intrathoracic compression than coughing, clearing secretions safely.'),
            ('Which position drains secretions from the lateral basal segment of the right lower lobe?', 'Supine flat', 'Left side-lying with foot of bed elevated ~18 inches (Trendelenburg)', 'Sitting upright leaning forward', 'Prone flat', 'B', 'Side-lying on the opposite (left) side with head-down tilt uses gravity to drain the right lateral basal segment.'),
            ('A key absolute contraindication to chest percussion / vibration includes:', 'Chronic productive bronchitis', 'Untreated tension pneumothorax, active hemoptysis, or unstable rib fractures', 'Post-operative atelectasis', 'Cystic fibrosis', 'B', 'Manual percussion must be avoided over rib fractures, severe osteoporosis, active hemoptysis, or untreated pneumothorax.'),
        ]
    },
    'clinical_general': {
        'definitions': [
            {'term': 'ICF Model (WHO)', 'hindi_term': 'डब्ल्यूएचओ आईसीएफ मॉडल (कार्यात्मक स्वास्थ्य ढांचा)', 'definition': 'International Classification of Functioning, Disability and Health: links Body Structure/Function, Activity, and Participation with contextual factors.'},
            {'term': 'SOAP Documentation', 'hindi_term': 'सोप क्लिनिकल नोट्स (S-O-A-P)', 'definition': 'Subjective, Objective, Assessment, and Plan clinical note format ensuring legal and clinical clarity.'},
            {'term': 'CBR Matrix (WHO)', 'hindi_term': 'समुदाय-आधारित पुनर्वास मैट्रिक्स', 'definition': 'Five core pillars of Community-Based Rehabilitation: Health, Education, Livelihood, Social, and Empowerment.'},
        ],
        'mcqs': [
            ('Under the WHO ICF framework, difficulty walking up stairs due to knee osteoarthritis is classified under:', 'Body Structure', 'Body Function', 'Activity Limitation', 'Environmental Barrier', 'C', 'Activity refers to execution of a task/action by an individual (walking, climbing, dressing); Participation is societal involvement.'),
            ('In Biostatistics, a p-value less than 0.05 (alpha = 0.05) in a physiotherapy RCT indicates:', '100% clinical cure', 'Statistical significance — probability of observing the result by chance is under 5%, rejecting the null hypothesis', 'Sample size was too small', 'High measurement bias', 'B', 'p < alpha supports rejecting the null hypothesis; clinicians must also verify Minimal Clinically Important Difference (MCID).'),
            ('Informed consent prior to physiotherapy examination requires explaining:', 'Only billing charges', 'Nature of assessment/treatment, expected benefits, potential risks, alternatives, and voluntary right to refuse', 'Hospital administration hierarchy', 'Research grant funding only', 'B', 'Ethical practice mandates full disclosure and voluntary informed patient consent before evaluation or intervention.'),
        ]
    }
}


# ------------------------------------------------------------------------------
# COMPLETE 34-SUBJECT BPT CURRICULUM BLUEPRINT (YEARS 1–4 + INTERNSHIP)
# ------------------------------------------------------------------------------
ACADEMIC_YEARS = [
    (1, 'First Year BPT', 'Semesters 1 & 2 — Pre-Clinical & Foundational Sciences',
     'Builds foundational mastery in Human Anatomy, Physiology, Biochemistry, and Introductory Biomechanics.', 44),
    (2, 'Second Year BPT', 'Semesters 3 & 4 — Para-Clinical & Core Physiotherapy Modalities',
     'Focuses on Exercise Therapy, Electrotherapy, Pathology, Microbiology, Pharmacology, Psychology & Patient Assessment.', 42),
    (3, 'Third Year BPT', 'Semesters 5 & 6 — Clinical Medical, Surgical & Diagnostic Sciences',
     'Integrates General Medicine, General Surgery, Orthopaedics, Neurology, Neurosurgery, Electrodiagnosis, Ethics & Community Medicine.', 40),
    (4, 'Fourth Year BPT', 'Semesters 7 & 8 — Specialized Physiotherapy Rehabilitation & Research',
     'Advanced physiotherapy rehabilitation across Musculoskeletal, Neurological, Cardiopulmonary, Sports, CBR, Prosthetics & Research.', 42),
    (5, 'Internship / Clinical Training', '6-Month Compulsory Rotatory Clinical Internship (Semester 9 Track)',
     'Supervised rotational hospital postings across Orthopaedic OPD, Neuro Rehab, ICU/Cardiopulmonary, Pediatrics & Community Clinics.', 16),
]

SEMESTERS = [
    (1, 1, 'Semester 1 (Year 1)', 'General & Musculoskeletal Anatomy, General Physiology, Biochemistry, Biomechanics I',
     'University Curriculum Notice: Credit distribution and paper groupings vary across RGUHS, MUHS, KUHS, GGSIPU, and UGC/NCAHP Allied Health frameworks. Core competencies remain standardized.'),
    (2, 1, 'Semester 2 (Year 1)', 'Regional & Neuroanatomy, Cardiorespiratory & Exercise Physiology, Neurophysiology, Biomechanics II',
     'University Curriculum Notice: Annual-pattern universities (e.g., some RGUHS/DU colleges) combine Sem 1 & 2 into Year 1 university examinations.'),
    (3, 2, 'Semester 3 (Year 2)', 'Exercise Therapy I (ROM, MMT, Stretching), Electrotherapy I, Pathology & Microbiology, Pharmacology',
     'University Curriculum Notice: Practical hours in Exercise Therapy & Electrotherapy are emphasized across all Indian & international physiotherapy boards.'),
    (4, 2, 'Semester 4 (Year 2)', 'Exercise Therapy II (PNF, Balance, Hydrotherapy), Electrotherapy II, Psychology/Sociology, Patient Assessment',
     'University Curriculum Notice: Clinical observation postings typically begin in Semester 4 across MUHS, KUHS, and UGC CBCS BPT programs.'),
    (5, 3, 'Semester 5 (Year 3)', 'General Medicine & Pediatrics, General Surgery & OBG, Orthopaedics & Traumatology, Neurology & Neurosurgery',
     'University Curriculum Notice: Clinical medical/surgical postings are paired with ward demonstrations in Semester 5.'),
    (6, 3, 'Semester 6 (Year 3)', 'Community Medicine, Diagnostic Imaging & EMG/NCV, Ethics & Jurisprudence, Pre-Clinical Assessment Lab',
     'University Curriculum Notice: Electrodiagnosis (SD Curve, EMG/NCV) may appear in Electrotherapy or Clinical Diagnosis depending on university ordinance.'),
    (7, 4, 'Semester 7 (Year 4)', 'Musculoskeletal Physiotherapy, Neurological Physiotherapy, Cardiopulmonary & ICU Physio, Research & Biostatistics',
     'University Curriculum Notice: Major clinical physiotherapy papers and UG dissertation proposal initiation occur in Semester 7.'),
    (8, 4, 'Semester 8 (Year 4)', 'Sports Physiotherapy, Community-Based Rehabilitation (CBR), Rehabilitation Medicine & Orthotics, Women Health & Ergonomics',
     'University Curriculum Notice: Research project submission and comprehensive clinical viva precede compulsory internship.'),
    (9, 5, 'Internship / Clinical Training (6 Months)', 'Rotatory Hospital Postings (Ortho, Neuro, ICU, CBR) & Clinical SOAP Case Conferences',
     'Compulsory 6-month (approx. 1000–1200 clinical hours) supervised rotatory clinical internship required prior to degree award.'),
]

# Tuple format:
# (sem_num, code, title, category, credits, theory_h, prac_h, video_key, domain_bank, intro, units_list)
# units_list: [(unit_title, [lesson1_title, lesson2_title]), ...]
SUBJECTS_BLUEPRINT = [
    # --- SEMESTER 1 ---
    (1, 'BPT-101', 'General Anatomy & Musculoskeletal Anatomy', 'Anatomy', 6, 90, 60, 'musculoskeletal_anatomy', 'anatomy',
     'Comprehensive study of general human anatomy, osteology, arthrology, myology, and regional musculoskeletal anatomy of upper & lower extremities for physiotherapists.',
     [('General Anatomy & Tissue Organization', ['Anatomical Planes, Terminology & Osteology Basics', 'Classification of Joints, Cartilage & Muscle Architecture']),
      ('Upper Limb Regional & Musculoskeletal Anatomy', ['Shoulder Complex, Rotator Cuff & Brachial Plexus', 'Arm, Forearm Compartments, Wrist & Hand Intrinsic Muscles']),
      ('Lower Limb Regional & Musculoskeletal Anatomy', ['Pelvis, Hip Joint, Gluteal Region & Sciatic Nerve', 'Knee Joint Complex, Leg Compartments & Ankle Foot Arches'])]),

    (1, 'BPT-102', 'General Physiology & Nerve-Muscle Physiology', 'Physiology', 5, 75, 45, 'neuro_exercise_physiology', 'physiology',
     'Explores cellular homeostasis, membrane transport, action potentials, blood composition, and neuromuscular excitation-contraction physiology.',
     [('General Cell & Blood Physiology', ['Cell Membrane Transport, Homeostasis & Osmosis', 'Hematology: RBC, WBC, Platelets & Hemostasis']),
      ('Nerve & Excitable Tissue Physiology', ['Resting Membrane Potential & Action Potential Propagation', 'Synaptic Transmission & Autonomic Nervous System Basics']),
      ('Muscle Physiology', ['Neuromuscular Junction & Excitation-Contraction Coupling', 'Sliding Filament Theory, Isometric vs Isotonic Contraction'])]),

    (1, 'BPT-103', 'General & Clinical Biochemistry', 'Biochemistry', 4, 60, 20, 'biochemistry', 'biochemistry',
     'Examines carbohydrate, lipid, and protein metabolism, acid-base balance, nutrition, and clinical biochemical markers relevant to musculoskeletal recovery and fatigue.',
     [('Macromolecules & Cellular Metabolism', ['Glycolysis, Glycogenolysis & Anaerobic Energy Systems', 'Krebs (TCA) Cycle, Electron Transport Chain & ATP Yield']),
      ('Clinical Biochemistry & Connective Tissue', ['Collagen Synthesis, Vitamin C/D & Bone Mineralization', 'Muscle Biomarkers: CK-MM, Lactate, Troponin & Renal Function']),
      ('Nutrition & Acid-Base Balance', ['Acid-Base Buffers, Metabolic vs Respiratory Acidosis', 'Clinical Nutrition for Healing, Sarcopenia & Athletes'])]),

    (1, 'BPT-104', 'Biomechanics & Kinesiology I (Basic Mechanics & Extremity Joints)', 'Biomechanics', 4, 60, 30, 'biomechanics_kinesiology', 'biomechanics',
     'Mechanical principles applied to human movement including force vectors, torque, anatomical levers, joint kinematics, and extremity biomechanics.',
     [('Foundational Biomechanics & Levers', ['Kinematics, Kinetics, Torque & Equilibrium in Human Motion', '1st, 2nd & 3rd Class Levers & Muscle Mechanical Advantage']),
      ('Joint Structure, Tissue Mechanics & Arthrokinematics', ['Stress-Strain Curves of Bone, Tendon, Ligament & Cartilage', 'Osteokinematics vs Arthrokinematics & Concave-Convex Rule']),
      ('Upper & Lower Extremity Joint Biomechanics', ['Scapulohumeral Rhythm & Elbow Carrying Angle Mechanics', 'Hip Pelvifemoral Mechanics, Knee Screw-Home & Patellofemoral Tracking'])]),

    # --- SEMESTER 2 ---
    (2, 'BPT-201', 'Regional Anatomy: Thorax, Abdomen, Pelvis & Neuroanatomy', 'Anatomy', 6, 90, 60, 'neuroanatomy', 'neuroanatomy',
     'Detailed regional human anatomy of thoracic/abdominal viscera plus comprehensive neuroanatomy of the spinal cord, brainstem, cerebrum, tracts, and cranial nerves.',
     [('Thorax, Abdomen & Pelvic Floor Regional Anatomy', ['Thoracic Cage, Diaphragm, Pleura & Heart Chambers', 'Abdominal Wall Layers, Psoas Major & Pelvic Floor Muscles']),
      ('Spinal Cord, Brainstem & Cranial Nerves', ['Spinal Cord Grey/White Matter, Dermatomes & Myotomes', 'Brainstem Nuclei, Cerebellum & Cranial Nerves I–XII']),
      ('Cerebral Cortex, Tracts & Blood Supply', ['Motor & Sensory Cortex Homunculus, Pyramidal & Extrapyramidal Tracts', 'Circle of Willis, MCA/ACA/PCA Territories & Ventricles'])]),

    (2, 'BPT-202', 'Cardiovascular, Respiratory & Exercise Physiology', 'Physiology', 5, 75, 45, 'cardio_resp_physiology', 'physiology',
     'Covers cardiac cycle hemodynamics, ECG interpretation, pulmonary ventilation/perfusion mechanics, and acute/chronic physiological adaptations to physical exercise.',
     [('Cardiovascular Physiology', ['Cardiac Conduction, Cardiac Cycle & Starling Law', 'Blood Pressure Regulation, Baroreceptors & ECG Waveforms']),
      ('Respiratory Physiology', ['Mechanics of Breathing, Lung Volumes & Spirometry', 'Alveolar Gas Exchange, Oxygen Dissociation Curve & Chemoreceptors']),
      ('Exercise Physiology', ['Acute Cardiorespiratory Responses & VO2 Max Physiology', 'Aerobic vs Resistance Training Adaptations & Fatigue Mechanisms'])]),

    (2, 'BPT-203', 'Neurophysiology & Special Senses', 'Physiology', 4, 60, 20, 'general_physiology', 'physiology',
     'Analyzes somatosensory pathways, stretch reflexes, muscle spindles, Golgi tendon organs, motor control hierarchy, vestibular balance, and pain modulation.',
     [('Sensory Receptors & Pain Physiology', ['Mechanoreceptors, Dorsal Column & Spinothalamic Pain Tracts', 'Gate Control Theory & Descending Analgesic Pathways']),
      ('Spinal Reflexes & Motor Control', ['Muscle Spindle, Golgi Tendon Organ & Myotatic Stretch Reflex', 'Basal Ganglia & Cerebellar Regulation of Posture & Movement']),
      ('Vestibular System & Autonomic Integration', ['Vestibulo-Ocular Reflex, Otoliths & Balance Physiology', 'Hypothalamic Thermoregulation & Stress Response'])]),

    (2, 'BPT-204', 'Biomechanics & Kinesiology II (Spine, Posture & Gait)', 'Biomechanics', 5, 65, 35, 'gait_posture', 'biomechanics',
     'Advanced kinesiology of the cervical, thoracic, and lumbar spine, temporomandibular joint, static/dynamic postural alignment, and normal vs pathological human gait.',
     [('Spinal & Pelvis Biomechanics', ['Intervertebral Disc Loading, Facet Kinematics & Coupling Motions', 'Lumbo-Pelvic Rhythm & Core Stabilization Mechanics']),
      ('Postural Biomechanics & Line of Gravity', ['Normal Standing Posture Alignment & Line of Gravity Deviations', 'Kyphotic, Lordotic, Sway-Back & Scoliotic Postural Mechanics']),
      ('Human Gait Cycle Analysis', ['8 Phases of Normal Gait (Stance 60% vs Swing 40%) & Determinants', 'Pathological Gaits: Trendelenburg, Circumduction, Steppage & Antalgic'])]),

    # --- SEMESTER 3 ---
    (3, 'BPT-301', 'Exercise Therapy I (ROM, MMT, Stretching & Strengthening)', 'Exercise Therapy', 6, 80, 90, 'exercise_therapy_rom_mmt', 'exercise_therapy',
     'Core practical and theoretical foundation of therapeutic exercise: active/passive ROM, universal goniometry, Manual Muscle Testing (0–5), stretching, and resistance training.',
     [('Range of Motion (ROM) & Goniometry', ['PROM, AAROM, AROM Indications, Precautions & End-Feels', 'Universal Goniometry Principles & Landmark Alignment']),
      ('Manual Muscle Testing (MMT) & Strength Assessment', ['Oxford 0–5 & Plus/Minus Grading, Gravity-Eliminated vs Resisted Testing', 'Myotomes, Substitution Patterns & Dynamometry']),
      ('Stretching & Progressive Resistance Exercise', ['Static, Ballistic & Contract-Relax Stretching Physiology', 'DeLorme vs Oxford Progressive Resistance & Open vs Closed Chain'])]),

    (3, 'BPT-302', 'Electrotherapy I (Low & Medium Frequency Currents)', 'Electrotherapy', 5, 70, 70, 'electrotherapy', 'electrotherapy',
     'Electrophysics and clinical application of galvanic, faradic, TENS, IFT, Russian currents, iontophoresis, and Strength-Duration (SD) curve electrodiagnosis.',
     [('Electrophysics & Nerve Excitation Principles', ['Rheobase, Chronaxie, Accommodation & Strength-Duration Curve', 'Skin Impedance, Electrode Placement & Patient Safety Checks']),
      ('Low Frequency Currents: Faradic, Galvanic & TENS', ['Interrupted Galvanic vs Surged Faradic for Innervated/Denervated Muscle', 'TENS Parameters (Conventional, Acupuncture, Burst) & Pain Gate']),
      ('Medium Frequency Currents & Biofeedback', ['Interferential Therapy (IFT) Quadripolar & Bipolar Beat Frequencies', 'Russian Current Strengthening, Iontophoresis & EMG Biofeedback'])]),

    (3, 'BPT-303', 'Pathology & Microbiology for Physiotherapy', 'Pre-Clinical Medical Sciences', 4, 60, 20, 'pathology_microbiology', 'clinical_general',
     'Study of cellular injury, acute/chronic inflammation, tissue repair, musculoskeletal pathology, CNS infections, and infection control in rehabilitation units.',
     [('General Pathology & Tissue Healing', ['Acute & Chronic Inflammation, Edema & Wound/Bone Fracture Healing', 'Thrombosis, Embolism, Infarction & Edema Pathophysiology']),
      ('Systemic Pathology Relevant to Rehab', ['Rheumatoid Arthritis, Osteoarthritis, Osteoporosis & Myopathies', 'COPD, Emphysema, Bronchiectasis & Atherothrombotic Stroke']),
      ('Clinical Microbiology & Asepsis', ['Hospital-Acquired Infections, Sterilization & ICU Hygiene Protocols', 'Poliomyelitis, Tuberculosis (Pott Spine) & Septic Arthritis'])]),

    (3, 'BPT-304', 'Pharmacology for Physiotherapy', 'Pre-Clinical Medical Sciences', 3, 45, 0, 'pharmacology', 'clinical_general',
     'Pharmacokinetics, pharmacodynamics, and rehabilitation impact of analgesics, NSAIDs, corticosteroids, muscle relaxants, anti-spasticity, bronchodilator, and cardiovascular drugs.',
     [('General Pharmacology & Pain Medications', ['Pharmacokinetics (ADME), Drug Interactions & Side Effects', 'NSAIDs, Opioids, Corticosteroids & Tissue Healing Implications']),
      ('Neuro & Musculoskeletal Pharmacology', ['Baclofen, Tizanidine, Botulinum Toxin & Anti-Parkinsonian Drugs', 'Anticonvulsants & Neuropathic Pain Agents during Rehab']),
      ('Cardiorespiratory Drug Considerations in Exercise', ['Beta-Blockers (Blunted Heart Rate), Anticoagulants & Bleed Precautions', 'Bronchodilators (SABA/LABA), Inhaler Timing & Diuretics'])]),

    # --- SEMESTER 4 ---
    (4, 'BPT-401', 'Exercise Therapy II (PNF, Balance, Hydrotherapy & Gait Training)', 'Exercise Therapy', 6, 80, 90, 'exercise_therapy_pnf', 'exercise_therapy',
     'Advanced therapeutic exercises covering PNF patterns, joint mobilization, balance/vestibular training, hydrotherapy, suspension therapy, breathing exercises, and assistive walking aids.',
     [('PNF & Neuromuscular Facilitation', ['PNF Philosophy, Basic Procedures & D1/D2 Upper/Lower Patterns', 'Rhythmic Initiation, Hold-Relax, Contract-Relax & Reversal Techniques']),
      ('Balance, Coordination, Suspension & Hydrotherapy', ['Frenkel Coordination Exercises, Berg Balance & Proprioceptive Training', 'Buoyancy, Hydrostatic Pressure & Suspension Therapy Mechanical Principles']),
      ('Assistive Devices, Mobility & Breathing Exercises', ['Crutch/Walker Fitting & 2/3/4-Point Gait Crutch Patterns', 'Diaphragmatic, Pursed-Lip & Segmental Breathing Exercises'])]),

    (4, 'BPT-402', 'Electrotherapy II (High Frequency, Ultrasound, Laser & Thermotherapy)', 'Electrotherapy', 6, 75, 75, 'electrotherapy', 'electrotherapy',
     'Therapeutic heating and non-thermal modalities: SWD, MWD, Ultrasound, Laser, UVR, Infrared, Wax bath, Moist Heat, Cryotherapy, and Mechanical Traction.',
     [('Superficial Heating & Cryotherapy Modalities', ['Paraffin Wax Bath, Hydrocollator Packs & Contrast Bath Protocols', 'Cryotherapy Physiology, Ice Massage, Cold Packs & Hunting Reaction']),
      ('Deep Heating & Acoustic Modalities', ['Short Wave Diathermy (SWD) Condenser/Cable & Pacemaker Safety', 'Therapeutic Ultrasound (1 vs 3 MHz), Phonophoresis & Cavitation']),
      ('Phototherapy & Mechanical Modalities', ['Low-Level Laser Therapy (LLLT), Infrared & UVR Dosimetry (MED)', 'Cervical & Lumbar Mechanical Traction Forces & Contraindications'])]),

    (4, 'BPT-403', 'Psychology & Sociology in Healthcare', 'Behavioral Sciences', 3, 45, 0, 'ethics_clinical_assessment', 'clinical_general',
     'Psychological adaptation to chronic disability, pain psychology, patient motivation, counseling communication, and sociological determinants of rehabilitation access.',
     [('Health Psychology & Adjustment to Disability', ['Kubler-Ross Grief Stages after Amputation, SCI & Stroke', 'Fear-Avoidance Beliefs, Chronic Pain Behavior & Motivational Interviewing']),
      ('Sociology & Family-Centered Rehabilitation', ['Socioeconomic Barriers, Stigma & Caregiver Burnout Prevention', 'Effective Therapeutic Alliance & Adherence Counseling'])]),

    (4, 'BPT-404', 'Clinical Education & Patient Assessment Foundations', 'Clinical Assessment', 4, 45, 45, 'ethics_clinical_assessment', 'clinical_general',
     'Structured physical examination training covering history taking, red-flag screening, vital signs, observation, palpation, special tests, neurological screening, and SOAP documentation.',
     [('Subjective Examination & Red Flag Screening', ['Structured History Taking, Pain Behavior (24-hr pattern) & SINSS', 'Cauda Equina, DVT, Fracture & Myelopathy Red Flags']),
      ('Objective Physical Examination & Special Tests', ['Vitals, Inspection, Palpation, End-Feel & Dermatomal/Myotomal Screening', 'Clustered Orthopaedic Special Tests & Sensitivity/Specificity']),
      ('Clinical Reasoning & SOAP Documentation', ['Writing Legal SOAP Notes (Subjective, Objective, Assessment, Plan)', 'Setting SMART Functional Short-Term & Long-Term Rehab Goals'])]),

    # --- SEMESTER 5 ---
    (5, 'BPT-501', 'General Medicine & Pediatrics for Physiotherapy', 'Clinical Medical Sciences', 5, 70, 30, 'general_medicine_surgery', 'clinical_general',
     'Clinical medicine across cardiovascular, pulmonary, endocrine, rheumatologic, and pediatric conditions requiring physiotherapy co-management.',
     [('Cardiopulmonary & Metabolic Medicine', ['Hypertension, IHD, Heart Failure, COPD, Asthma & Pneumonia', 'Diabetes Mellitus, Diabetic Neuropathy & Obesity Rehab Safety']),
      ('Rheumatology & Autoimmune Disorders', ['Rheumatoid Arthritis, Ankylosing Spondylitis, SLE & Fibromyalgia', 'Gout, Osteomalacia & Medical Management Implications']),
      ('Clinical Pediatrics & Developmental Milestones', ['Gross/Fine Motor Milestones, APGAR & Primitive Reflexes', 'Cerebral Palsy Classification, Muscular Dystrophy & Rickets'])]),

    (5, 'BPT-502', 'General Surgery, Obstetrics & Gynecology', 'Clinical Medical Sciences', 4, 60, 20, 'general_medicine_surgery', 'clinical_general',
     'Surgical principles, pre/post-operative thoracic and abdominal complications, burns, amputations, mastectomy, and obstetric/pelvic floor conditions.',
     [('General & Thoracic/Abdominal Surgery', ['Post-Op Pulmonary Complications, DVT Prevention & Incisional Care', 'Laparotomy, Thoracotomy, CABG Sternotomy & Early Mobilization']),
      ('Burns, Plastic Surgery & Amputations', ['Rule of Nines, Burn Contracture Splinting & Skin Graft Care', 'Amputation Levels (BKA/AKA/Transradial) & Stump Shaping']),
      ('Obstetrics, Gynecology & Pelvic Health', ['Antenatal/Postnatal Anatomical Changes & Diastasis Recti', 'Pelvic Floor Dysfunction, Stress Incontinence & Cesarean Recovery'])]),

    (5, 'BPT-503', 'Orthopaedics & Traumatology', 'Orthopaedics', 5, 75, 40, 'orthopaedics', 'orthopaedics',
     'Fracture classifications, bone healing stages, internal/external fixation, dislocations, sports ligament tears, spinal disc prolapse, and degenerative joint pathologies.',
     [('Fractures, Dislocations & Soft Tissue Trauma', ['Fracture Classification, Healing Phases & Complications (Malunion, CRPS)', 'Colles, Supracondylar Humerus, Neck of Femur & Tibial Fractures']),
      ('Degenerative, Inflammatory & Pediatric Orthopaedics', ['Osteoarthritis (Hip/Knee), Cervical/Lumbar Spondylosis & PIVD', 'CTEV (Clubfoot), DDH, Perthes Disease & Adolescent Idiopathic Scoliosis']),
      ('Orthopaedic Surgeries & Arthroplasty', ['ORIF, Ilizarov External Fixator, ACL Reconstruction & Rotator Cuff Repair', 'Total Knee Replacement (TKR) & Total Hip Replacement (THR) Precautions'])]),

    (5, 'BPT-504', 'Neurology & Neurosurgery', 'Neurology', 5, 75, 40, 'neurology_neurosurgery', 'neurology',
     'Clinical localization and medical-surgical management of stroke, spinal cord injury, TBI, Parkinsonism, MS, Guillain-Barre syndrome, peripheral neuropathies, and neurosurgeries.',
     [('Cerebrovascular, Cortical & Extrapyramidal Disorders', ['Ischemic vs Hemorrhagic Stroke Syndromes (MCA/ACA/Brainstem)', 'UMN vs LMN Differentiation, Parkinson Disease & Multiple Sclerosis']),
      ('Spinal Cord, Neuromuscular & Peripheral Nerve Lesions', ['ASIA Spinal Cord Injury Classification & Spinal Shock', 'GBS, Myasthenia Gravis, Bell Palsy & Radial/Ulnar/Sciatic Palsies']),
      ('Neurosurgical Conditions & ICU Neurology', ['Traumatic Brain Injury (GCS), Craniotomy & ICP Monitoring Precautions', 'Spinal Laminectomy, Discectomy, Hydrocephalus & Shunts'])]),

    # --- SEMESTER 6 ---
    (6, 'BPT-601', 'Community Medicine & Epidemiology', 'Public Health', 3, 45, 15, 'cbr_rehab', 'clinical_general',
     'Preventive healthcare, epidemiology principles, disability burden, occupational hazards, maternal/child health, and national rehabilitation policies.',
     [('Epidemiology & Disease Prevention Levels', ['Primary, Secondary & Tertiary Prevention; Incidence vs Prevalence', 'Screening Sensitivity, Specificity & Disability Indices (DALYs)']),
      ('Occupational & Environmental Health', ['Occupational Lung Diseases, Repetitive Strain & Ergonomic Prevention', 'National Disability Acts (RPWD Act) & WHO Primary Health Care'])]),

    (6, 'BPT-602', 'Diagnostic Imaging & Electrodiagnosis (EMG / NCV)', 'Clinical Diagnostics', 4, 50, 30, 'neurology_neurosurgery', 'neurology',
     'Interpretation of musculoskeletal X-rays, MRI/CT, ultrasound imaging, and clinical electrodiagnosis including Strength-Duration curves, Nerve Conduction Velocity (NCV), and EMG.',
     [('Musculoskeletal & Chest Radiology Interpretation', ['ABCS X-Ray Interpretation: Alignment, Bones, Cartilage, Soft Tissue', 'Spine MRI (Disc Herniation, Stenosis) & Chest X-Ray Consolidation']),
      ('Clinical Electrodiagnosis: SD Curve, NCV & EMG', ['Strength-Duration Curve: Partial vs Complete Denervation', 'Motor/Sensory NCV, H-Reflex, F-Wave & Needle EMG Fibrillations'])]),

    (6, 'BPT-603', 'Ethics, Jurisprudence & Professional Practice in Physiotherapy', 'Professional Practice', 3, 45, 0, 'ethics_clinical_assessment', 'clinical_general',
     'Biomedical ethics, autonomous physiotherapy practice, scope of practice boundaries, informed consent, medico-legal record keeping, and professional governance (NCAHP/WCPT).',
     [('Bioethics & Scope of Practice', ['Autonomy, Beneficence, Non-Maleficence & Justice in Clinical Care', 'Professional Scope, Supervision Mandates & Interdisciplinary Referrals']),
      ('Medico-Legal Documentation & Clinic Management', ['Informed Consent, Confidentiality (HIPAA/DPDP) & Legal Audits', 'Physiotherapy Department Quality Assurance & Patient Safety'])]),

    (6, 'BPT-604', 'Evidence-Based Practice & Pre-Clinical Assessment Lab', 'Clinical Assessment', 4, 40, 50, 'joint_mobilization', 'exercise_therapy',
     'Bridging clinical science and practical examination: formulating PICO questions, appraising clinical trials (PEDro scale), and performing integrated pre-clinical assessments.',
     [('Evidence-Based Physiotherapy (EBP)', ['Formulating PICO Questions & Critical Appraisal (PEDro Scale, RCTs)', 'Outcome Measures: VAS, NDI, ODI, DASH, WOMAC, FIM & Barthel Index']),
      ('Integrated Pre-Clinical Evaluation Drills', ['Differential Diagnosis: Mechanical vs Inflammatory vs Neurogenic Pain', 'Supervised Mock Case Evaluation & Viva Preparation'])]),

    # --- SEMESTER 7 ---
    (7, 'BPT-701', 'Musculoskeletal & Orthopaedic Physiotherapy', 'Rehabilitation', 6, 85, 80, 'musculoskeletal_physio', 'orthopaedics',
     'Evidence-based assessment and physiotherapy management of fractures, joint replacements, tendinopathies, spinal pain syndromes, peripheral joint dysfunctions, and manual therapy.',
     [('Upper & Lower Limb Orthopaedic Physiotherapy', ['Frozen Shoulder, Rotator Cuff, Tennis Elbow & Carpal Tunnel Rehab', 'Knee OA, Meniscal Injury, TKR & THR Accelerated Protocols']),
      ('Spinal Dysfunction & Manual Therapy (Maitland / McKenzie)', ['Mechanical Low Back Pain, Lumbar Radiculopathy & McKenzie MDT', 'Cervicogenic Headache, Whiplash & Maitland Joint Mobilization Grades']),
      ('Post-Fracture & Amputee Rehabilitation', ['Phase-Wise Fracture Rehab (Immobilization vs Mobilization Phase)', 'Pre-Prosthetic Stump Conditioning, Desensitization & Gait Training'])]),

    (7, 'BPT-702', 'Neurological Physiotherapy & Neuro-Rehabilitation', 'Rehabilitation', 6, 85, 80, 'neuro_physio', 'neurology',
     'Comprehensive neurorehabilitation using Bobath/NDT, Brunnstrom, PNF, MRP (Carr & Shepherd), CIMT, and task-specific gait training across stroke, SCI, TBI, PD, and pediatric CP.',
     [('Stroke & Acquired Brain Injury Rehabilitation', ['Bobath/NDT Handling, Motor Relearning Program & CIMT Protocols', 'Shoulder Subluxation Prevention, Pusher Syndrome & Gait Re-education']),
      ('Spinal Cord Injury & Neurodegenerative Rehab', ['SCI Level-Wise Functional Goals (C5–L4), Transfers & Wheelchair Skills', 'Parkinson Cueing Strategies (LSVT BIG), Multiple Sclerosis Fatigue Mgmt']),
      ('Pediatric Neuro & Peripheral Nerve Rehab', ['Cerebral Palsy NDT/Habilitation, Developmental Therapy & Orthotics', 'Bell Palsy Facial Retraining, Wrist/Foot Drop Splinting & Nerve Gliding'])]),

    (7, 'BPT-703', 'Cardiopulmonary & Intensive Care Physiotherapy', 'Rehabilitation', 5, 70, 60, 'cardiopulm_physio', 'cardiopulmonary',
     'Airway clearance techniques, ICU mechanical ventilation physiotherapy, Phase I–IV cardiac rehabilitation, pulmonary rehab for COPD, and post-CABG recovery.',
     [('ICU & Acute Respiratory Physiotherapy', ['Ventilator Modes, ABG Interpretation, Suctioning & Early ICU Mobility', 'ACBT, Autogenic Drainage, Postural Drainage & Percussion/Vibration']),
      ('Cardiac Rehabilitation (Phases I–IV)', ['Inpatient Post-MI / Post-CABG Sternal Precautions & Graded Ambulation', 'Outpatient Exercise Prescription (Karvonen HRR, RPE) & Risk Stratification']),
      ('Pulmonary Rehabilitation & Vascular Rehab', ['COPD, Asthma & Bronchiectasis Endurance Training & Energy Conservation', 'Peripheral Arterial Disease & Venous Lymphedema Compression Therapy'])]),

    (7, 'BPT-704', 'Research Methodology & Biostatistics', 'Research', 4, 60, 20, 'research_biostat', 'clinical_general',
     'Study designs (RCT, Cohort, Case-Control), sampling, validity/reliability, descriptive/inferential statistics (t-test, ANOVA, Chi-square, correlation), and UG thesis writing.',
     [('Research Methodology & Study Designs', ['Experimental (RCT), Quasi-Experimental, Observational & Systematic Reviews', 'Sampling Techniques, Blinding, Bias Control & Ethical Clearance (IEC)']),
      ('Biostatistics & Clinical Significance', ['Normal Distribution, Mean/SD, Median/IQR & Confidence Intervals', 'Parametric vs Non-Parametric Tests (t-test, ANOVA, Mann-Whitney, p-value)'])]),

    # --- SEMESTER 8 ---
    (8, 'BPT-801', 'Sports Physiotherapy & Athletic Rehabilitation', 'Sports Physiotherapy', 5, 65, 55, 'sports_physio', 'orthopaedics',
     'On-field injury prevention, taping/strapping, ACL & hamstring return-to-sport criteria, throwing shoulder biomechanics, ankle sprains, and sports periodization.',
     [('On-Field Acute Sports Injury & Taping', ['PEACE & LOVE Protocol, Concussion Screening & Rigid/Kinesio Taping', 'Ankle Sprains (ATFL), Meniscal Tears & Acute Hamstring Strains']),
      ('Return-to-Sport (RTS) & Biomechanical Conditioning', ['ACL Reconstruction Phase-by-Phase Criteria & Hop Test Symmetry', 'Plyometrics, Agility Drills, Kinetic Chain & Overuse Tendinopathy'])]),

    (8, 'BPT-802', 'Community-Based Rehabilitation (CBR) & Geriatric Physiotherapy', 'Community Rehab', 5, 65, 45, 'cbr_rehab', 'clinical_general',
     'WHO CBR matrix, rural disability outreach, barrier-free home modifications, geriatric fall-prevention balance programs, sarcopenia reversal, and osteoporosis exercise safety.',
     [('Community-Based Rehabilitation (CBR)', ['WHO CBR Matrix (Health, Education, Livelihood, Social, Empowerment)', 'Architectural Accessibility, Ramps & Low-Cost Rural Assistive Aids']),
      ('Geriatric Physiotherapy & Fall Prevention', ['Multifactorial Fall Risk (TUG, Berg), Osteoporosis Safe Loading & Sarcopenia', 'Dementia Mobility Support & Multidisciplinary Elder Care'])]),

    (8, 'BPT-803', 'Rehabilitation Medicine, Prosthetics & Orthotics', 'Rehabilitation', 5, 65, 45, 'cbr_rehab', 'orthopaedics',
     'Prescribing, fitting, and biomechanical checkout of upper/lower limb orthoses (AFO, KAFO, TLSO) and prostheses (PTB, SACH foot, microprocessor knees), plus wheelchair seating.',
     [('Lower & Upper Limb Orthotics & Spinal Bracing', ['AFO (Solid, Articulated, PLS), KAFO & Knee Bracing Biomechanics', 'Spinal Orthoses (SOMI, Milwaukee, Taylor, Jewett) & Cock-Up Splints']),
      ('Prosthetics & Wheelchair Prescription', ['Transtibial (PTB) & Transfemoral Socket Alignment & Gait Deviations', 'Wheelchair Seating Pressure Relief, Cushion Selection & Propulsion'])]),

    (8, 'BPT-804', 'Women Health, Oncology & Industrial Ergonomics Physiotherapy', 'Specialty Rehab', 4, 55, 35, 'exercise_therapy_pnf', 'exercise_therapy',
     'Specialized physiotherapy in pelvic floor rehabilitation, pregnancy/postpartum exercise, breast cancer lymphedema management, palliative care, and workplace ergonomic assessment.',
     [('Women Health & Pelvic Floor Physiotherapy', ['Antenatal/Postnatal Conditioning, Diastasis Recti & Pelvic Floor Biofeedback', 'PCOS Metabolic Exercise, Osteopenia & Menopause Musculoskeletal Care']),
      ('Oncology Rehabilitation & Ergonomics', ['Post-Mastectomy Shoulder Mobility & Complex Decongestive Therapy (CDT)', 'RULA/REBA Ergonomic Workstation Audit & Industrial Back Care'])]),

    # --- INTERNSHIP / CLINICAL TRAINING (SEMESTER 9) ---
    (9, 'BPT-901', 'Clinical Rotations: Ortho, Neuro, ICU & Community OPD', 'Internship', 10, 20, 300, 'musculoskeletal_physio', 'clinical_general',
     'Compulsory supervised clinical rotation integrating real-world orthopaedic OPD, neurological rehab wards, cardiothoracic ICU, pediatric therapy, and community health outreach.',
     [('Musculoskeletal & Sports Clinical Rotation', ['Supervised OPD Evaluation, Differential Diagnosis & Manual Therapy Plans', 'Post-Operative TKR/ACL & Fracture Clinic Progress Tracking']),
      ('Neurology, ICU & Community Rotations', ['Bedside Stroke/SCI Neuro Rehab & ICU Ventilator Airway Clearance', 'Community Camp Disability Screening & Assistive Aid Fitting'])]),

    (9, 'BPT-902', 'Clinical Case Conferences & SOAP Documentation Mastery', 'Internship', 6, 30, 120, 'ethics_clinical_assessment', 'clinical_general',
     'Case presentations, multidisciplinary clinical rounds, outcome measure auditing, legal SOAP documentation, and patient/caregiver education under senior clinician mentorship.',
     [('Integrated Clinical Case Conferences', ['Presenting Full Multidisciplinary Patient Case Workups (ICF + SOAP)', 'Evidence-Based Outcome Auditing & Discharge Planning']),
      ('Clinical Safety, Red Flags & Supervisor Sign-Off', ['Recognizing Medical Emergencies During Therapy & Safe Escalation', 'Preparing Final Internship Logbook & Licensing Exam Readiness'])]),
]


# ------------------------------------------------------------------------------
# 10 DEDICATED BPT PRACTICAL LEARNING MODULES
# ------------------------------------------------------------------------------
PRACTICAL_MODULES = [
    {
        'slug': 'rom-assessment-goniometry',
        'title': 'Range of Motion (ROM) Assessment & Universal Goniometry',
        'category': 'Assessment',
        'clinical_area': 'Exercise Therapy & Musculoskeletal Lab',
        'video_key': 'exercise_therapy_rom_mmt',
        'diagram_svg_key': 'rom',
        'equipment_needed': '360° Universal Goniometer (12-inch & 6-inch), Plinth, Skin marker, Record sheet',
        'indications': 'Baseline joint stiffness documentation, post-fracture/surgical mobility tracking, contracture monitoring, medico-legal disability evaluation.',
        'contraindications': 'Acute unstable fracture, suspected joint dislocation, immediately post-tendon/ligament repair against surgeon restriction, severe acute infection/hemarthrosis.',
        'normal_values_reference': 'Shoulder Flexion: 0–180° | Shoulder Abduction: 0–180° | Elbow Flexion: 0–145° | Hip Flexion: 0–120° | Knee Flexion: 0–135° | Ankle Dorsiflexion: 0–20°',
        'clinical_notes': 'Always measure Active ROM (AROM) before Passive ROM (PROM) to evaluate contractile vs inert tissue restriction and identify normal/abnormal end-feels (bony, soft tissue, capsular, empty).',
        'steps': [
            {'step': 1, 'title': 'Patient Positioning & Draping', 'detail': 'Place patient in anatomical starting position (e.g., supine for shoulder/hip flexion) so joint capsule is relaxed and neighboring segments do not substitute.'},
            {'step': 2, 'title': 'Stabilization of Proximal Segment', 'detail': 'Manually stabilize the proximal bone (e.g., scapula for shoulder, pelvis for hip) before moving the distal lever.'},
            {'step': 3, 'title': 'Bony Landmark Palpation & Axis Alignment', 'detail': 'Place the goniometer fulcrum over the axis of rotation, stationary arm parallel to proximal midline, and movable arm along distal segment landmark.'},
            {'step': 4, 'title': 'Perform AROM then PROM & Note End-Feel', 'detail': 'Instruct patient to move actively through pain-free arc; gently guide PROM at end-range to classify end-feel and read degrees precisely.'},
            {'step': 5, 'title': 'Bilateral Comparison & SOAP Recording', 'detail': 'Compare with unaffected contralateral limb and record exact arc (e.g., Right Knee Flexion AROM: 10°–115°, firm capsular end-feel).'}
        ]
    },
    {
        'slug': 'manual-muscle-testing-mmt',
        'title': 'Manual Muscle Testing (MMT — Oxford 0–5 Grading)',
        'category': 'Assessment',
        'clinical_area': 'Neuromuscular & Orthopaedic Assessment',
        'video_key': 'exercise_therapy_rom_mmt',
        'diagram_svg_key': 'mmt',
        'equipment_needed': 'Treatment plinth, Pillow/bolster, Gravity-eliminated powder board (optional), Recording chart',
        'indications': 'Evaluating focal lower motor neuron weakness, myotome screening, pre/post strengthening progress, orthotic prescription.',
        'contraindications': 'Unhealed fracture, acute inflammation/joint effusion, severe cardiovascular instability (avoid Valsalva during maximal break test), UMN severe spasticity (MMT invalidates true voluntary strength).',
        'normal_values_reference': 'Grade 0: Zero (no contraction) | Grade 1: Trace flicker | Grade 2: Full ROM gravity-eliminated | Grade 3: Full ROM against gravity | Grade 4: Moderate resistance | Grade 5: Normal maximal resistance',
        'clinical_notes': 'Apply manual resistance perpendicular to the distal bone just proximal to the next joint (never across two joints unless testing two-joint muscle specifically). Avoid breath-holding.',
        'steps': [
            {'step': 1, 'title': 'Screen Available PROM First', 'detail': 'Confirm passive joint range first because joint contracture limits MMT motion even if muscle is strong.'},
            {'step': 2, 'title': 'Position Against Gravity (Test Grade 3 Baseline)', 'detail': 'Position patient so the limb must lift vertically upward against gravity through full available range.'},
            {'step': 3, 'title': 'Stabilize Proximal Origin', 'detail': 'Firmly stabilize proximal bone to eliminate trick movements or trunk leaning substitution.'},
            {'step': 4, 'title': 'Apply Break Test (Grades 4 & 5)', 'detail': 'At end or mid-range, ask patient to "hold against my push" and slowly build resistance over 2–3 seconds to differentiate Grade 4 vs 5.'},
            {'step': 5, 'title': 'Gravity-Eliminated Plane (If < Grade 3)', 'detail': 'Reposition horizontally (e.g., side-lying for quadriceps) if patient cannot lift against gravity; palpate tendon for Grade 1 vs Grade 0.'}
        ]
    },
    {
        'slug': 'gait-analysis-clinical',
        'title': 'Normal & Pathological Gait Analysis Laboratory',
        'category': 'Gait & Posture',
        'clinical_area': 'Biomechanics & Neuro-Ortho Rehab',
        'video_key': 'gait_posture',
        'diagram_svg_key': 'gait',
        'equipment_needed': '10-meter flat unobstructed walkway, Stopwatch, Floor tape markers, Mirror/Grid chart',
        'indications': 'Lower limb orthopaedic recovery, stroke/SCI gait training, orthotic/prosthetic checkout, geriatric fall-risk screening.',
        'contraindications': 'Unstable weight-bearing status (NWB fracture), severe orthostatic hypotension, acute vestibular vertigo without gait belt and support.',
        'normal_values_reference': 'Stance Phase: 60% | Swing Phase: 40% | Step Length: ~72 cm | Cadence: 100–120 steps/min | Base of Support: 5–10 cm | Knee Flexion at Initial Swing: ~60°',
        'clinical_notes': 'Observe systematically from feet upward across lateral, anterior, and posterior views. Always distinguish primary impairment from compensatory substitution (e.g., vaulting to clear a foot drop).',
        'steps': [
            {'step': 1, 'title': 'Safety Check & Footwear Inspection', 'detail': 'Check weight-bearing orders, secure gait belt if balance is compromised, and note wear patterns on shoe soles.'},
            {'step': 2, 'title': 'Observe Temporal-Spatial Parameters', 'detail': 'Measure 10-meter walk velocity, cadence, step symmetry, and base width.'},
            {'step': 3, 'title': 'Analyze Stance Sub-Phases (0%–60%)', 'detail': 'Evaluate Initial Contact (Heel Strike), Loading Response, Mid-Stance (single-limb stability), Terminal Stance, and Pre-Swing.'},
            {'step': 4, 'title': 'Analyze Swing Sub-Phases (60%–100%)', 'detail': 'Check Initial Swing (toe clearance), Mid-Swing (ankle dorsiflexion to neutral), and Terminal Swing (hamstring deceleration).'},
            {'step': 5, 'title': 'Classify Pathological Deviations', 'detail': 'Identify Trendelenburg drop (gluteus medius), Circumduction (spastic hemiplegia), High-Steppage (peroneal nerve), or Antalgic (shortened painful stance).'}
        ]
    },
    {
        'slug': 'posture-assessment-plumb-line',
        'title': 'Static & Dynamic Posture Assessment (Plumb-Line Analysis)',
        'category': 'Gait & Posture',
        'clinical_area': 'Biomechanics & Ergonomics Lab',
        'video_key': 'gait_posture',
        'diagram_svg_key': 'posture',
        'equipment_needed': 'Postural grid chart, Ceiling-suspended plumb line, Non-reflective landmarks/stickers',
        'indications': 'Neck/back pain evaluation, scoliosis screening (Adams Forward Bend Test), workplace ergonomics, upper/lower crossed syndromes.',
        'contraindications': 'Acute spinal trauma, inability to stand safely unassisted (assess seated posture instead).',
        'normal_values_reference': 'Lateral Plumb Line: External auditory meatus -> Acromion -> Bodies of lumbar vertebrae -> Slightly posterior to hip joint -> Slightly anterior to knee axis -> Slightly anterior to lateral malleolus',
        'clinical_notes': 'Use minimal appropriate clothing/markers to visualize bony landmarks (ASIS, PSIS, inferior scapular angles, mastoid processes) accurately.',
        'steps': [
            {'step': 1, 'title': 'Anterior View Inspection', 'detail': 'Check head tilt, clavicle/acromion symmetry, carrying angle, ASIS level, patellar squinting, and medial longitudinal foot arches.'},
            {'step': 2, 'title': 'Lateral View Plumb-Line Alignment', 'detail': 'Screen for Forward Head Posture, rounded shoulders, thoracic hyperkyphosis, lumbar hyperlordosis, anterior pelvic tilt, and genu recurvatum.'},
            {'step': 3, 'title': 'Posterior View & Spine Symmetry', 'detail': 'Assess mastoid level, scapular winging/protraction, PSIS dimples, popliteal creases, and calcaneal valgus/varus.'},
            {'step': 4, 'title': 'Adams Forward Bend Test (Scoliosis Screen)', 'detail': 'Ask patient to bend forward slowly with palms together; inspect for unilateral thoracic or lumbar rib hump.'},
            {'step': 5, 'title': 'Dynamic Functional Posture Correlation', 'detail': 'Correlate structural vs postural (correctable) asymmetries with muscle length/strength testing (e.g., Janda Upper Crossed Syndrome).'}
        ]
    },
    {
        'slug': 'joint-mobilization-maitland',
        'title': 'Peripheral & Spinal Joint Mobilization (Maitland & Kaltenborn)',
        'category': 'Manual Therapy',
        'clinical_area': 'Orthopaedic Manual Therapy Lab',
        'video_key': 'joint_mobilization',
        'diagram_svg_key': 'mobilization',
        'equipment_needed': 'Hi-Lo treatment table, Mobilization belt, Wedge/Bolster, Towel rolls',
        'indications': 'Hypomobile stiff joints, painful capsular restriction (e.g., adhesive capsulitis), post-immobilization stiffness, joint pain modulation.',
        'contraindications': 'Hypermobility/instability, acute fracture, joint infection/septic arthritis, malignancy, acute RA flare, severe osteoporosis, vertebral artery insufficiency (cervical).',
        'normal_values_reference': 'Maitland Grade I: Small amplitude before resistance (pain) | Grade II: Large amplitude within resistance-free zone (pain) | Grade III: Large amplitude into resistance (stiffness) | Grade IV: Small amplitude at end-range resistance (stiffness)',
        'clinical_notes': 'Apply the Concave-Convex Rule strictly to pick glide direction. Place joint in Resting (Loose-Packed) Position during initial pain-relieving glides.',
        'steps': [
            {'step': 1, 'title': 'Determine Joint Restriction vs Pain Dominance', 'detail': 'Select Grade I–II oscillations if pain limits motion before tissue resistance; Grade III–IV if stiffness dominates without acute irritability.'},
            {'step': 2, 'title': 'Position in Loose-Packed (Resting) Position', 'detail': 'Place joint capsule at minimal tension (e.g., Shoulder 55° abduction, 30° horizontal adduction) and stabilize proximal bone.'},
            {'step': 3, 'title': 'Identify Concave-Convex Glide Direction', 'detail': 'Keep gliding force parallel to the concave joint treatment plane while holding close to the joint line.'},
            {'step': 4, 'title': 'Execute Graded Rhythmic Oscillations', 'detail': 'Perform 2–3 oscillations per second for 30–60 seconds (or sustained Grade II–III Kaltenborn stretch for 6–10 seconds).'},
            {'step': 5, 'title': 'Immediate Test-Retest Verification', 'detail': 'Re-check AROM and pain VAS immediately after 3 sets to confirm improvement and avoid post-treatment soreness.'}
        ]
    },
    {
        'slug': 'therapeutic-exercises-pnf',
        'title': 'Therapeutic Exercises, Stretching & PNF Patterns',
        'category': 'Manual Therapy',
        'clinical_area': 'Therapeutic Exercise Gymnasium',
        'video_key': 'exercise_therapy_pnf',
        'diagram_svg_key': 'pnf',
        'equipment_needed': 'TheraBands, Free weights, Swiss ball, Parallel bars, Mat, Wobble board',
        'indications': 'Muscle weakness, myofascial tightness, post-surgical functional retraining, neuromuscular coordination deficits, balance impairment.',
        'contraindications': 'Acute muscle tear (<48–72 hrs), unstable angina, acute inflammatory arthritis, bony block limiting ROM.',
        'normal_values_reference': 'Static Stretch Hold: 15–30s x 3–4 reps | Strengthening Hypertrophy: 8–12 RM, 2–3 sets | Endurance: 15–25 reps @ 40–60% 1RM',
        'clinical_notes': 'Ensure proper alignment, rhythmic breathing (exhale on exertion), and gradual progression from Isometric -> Assistive -> Active -> Resisted -> Plyometric.',
        'steps': [
            {'step': 1, 'title': 'Warm-Up & Mobility Preparation', 'detail': 'Begin with 5 minutes low-load rhythmic ROM or gentle cycling to raise muscle temperature and tissue extensibility.'},
            {'step': 2, 'title': 'Targeted Static or PNF Hold-Relax Stretching', 'detail': 'Elongate shortened antagonist slowly to mild tension; for PNF Hold-Relax, apply 6-second submaximal isometric hold followed by gentle deeper stretch.'},
            {'step': 3, 'title': 'PNF Diagonal Functional Pattern (D1 / D2)', 'detail': 'Guide diagonal spiral motion with tactile manual contact, visual tracking, and clear verbal cues ("Turn palm up and reach across!").'},
            {'step': 4, 'title': 'Closed-Chain Progressive Strengthening', 'detail': 'Incorporate functional squats, step-ups, or wall slides with controlled eccentric lowering.'},
            {'step': 5, 'title': 'Proprioception & Cool-Down', 'detail': 'Finish with single-leg stance progression or perturbation drills plus relaxed diaphragmatic breathing.'}
        ]
    },
    {
        'slug': 'electrotherapy-modalities-lab',
        'title': 'Electrotherapy Modality Demonstrations (TENS, IFT, Ultrasound, SWD)',
        'category': 'Electrotherapy',
        'clinical_area': 'Electrophysical Agents Laboratory',
        'video_key': 'electrotherapy',
        'diagram_svg_key': 'electro',
        'equipment_needed': 'TENS unit, IFT unit, 1/3 MHz Ultrasound machine, Coupling gel, Carbon-rubber electrodes, Moist sponges, Sensory testing kit',
        'indications': 'Acute/chronic musculoskeletal pain (TENS/IFT), tendinopathy/scar tissue softening (Ultrasound), subacute muscle spasm (SWD/Moist Heat).',
        'contraindications': 'Cardiac pacemaker, active malignancy, pregnancy (over abdomen/pelvis), impaired thermal/pinprick sensation, DVT, open infected wounds, metallic implants (SWD/MWD).',
        'normal_values_reference': 'Conventional TENS: 80–120 Hz, 50–100 µs | IFT Beat: 80–120 Hz (pain) or 1–10 Hz (chronic) | Ultrasound: 1 MHz (deep 3–5cm) / 3 MHz (superficial 1–2cm), 0.5–1.5 W/cm²',
        'clinical_notes': 'MANDATORY SAFETY RULE: Always perform sharp/dull or hot/cold skin sensation testing and verify machine zero-start check before turning up intensity.',
        'steps': [
            {'step': 1, 'title': 'Absolute Contraindication Screening', 'detail': 'Ask specifically about cardiac pacemakers, metal implants, pregnancy, active bleeding, or tumor history before touching equipment.'},
            {'step': 2, 'title': 'Skin Inspection & Thermal/Pinprick Sensory Test', 'detail': 'Inspect skin for cuts, rashes, or scars; verify intact sharp/dull (for electrical) or hot/cold (for thermal) sensation.'},
            {'step': 3, 'title': 'Electrode / Coupling Media Preparation', 'detail': 'Thoroughly moisten electrode sponges (IFT) or apply generous ultrasound gel (no air gaps); position electrodes securely without crossing anterior neck/heart.'},
            {'step': 4, 'title': 'Parameter Selection & Slow Intensity Ramp', 'detail': 'Set frequency, mode (pulsed vs continuous), and timer (10–20 min); slowly increase output until patient reports comfortable tingling/warmth (no burning).'},
            {'step': 5, 'title': 'Continuous Ultrasound Head Movement & Post-Check', 'detail': 'Keep ultrasound transducer moving continuously (~4 cm/s) over 2x ERA area; zero dials before removing electrodes and inspect skin.'}
        ]
    },
    {
        'slug': 'patient-assessment-soap',
        'title': 'Comprehensive Patient Assessment & SOAP Examination',
        'category': 'Assessment',
        'clinical_area': 'Outpatient Clinical Diagnostic Wing',
        'video_key': 'ethics_clinical_assessment',
        'diagram_svg_key': 'soap',
        'equipment_needed': 'Stethoscope, BP cuff, Pulse oximeter, Reflex hammer, Tuning fork, Measuring tape, Goniometer',
        'indications': 'Mandatory initial evaluation for every new outpatient, inpatient, or rehabilitation referral prior to designing a treatment plan.',
        'contraindications': 'Unstable vitals (HR >130 resting, BP >180/110, SpO2 <88%) require immediate physician escalation before physical testing.',
        'normal_values_reference': 'HR: 60–100 bpm | BP: ~120/80 mmHg | RR: 12–20 breaths/min | SpO2: 95–100% | VAS Pain: 0–10',
        'clinical_notes': 'Follow SINSS (Severity, Irritability, Nature, Stage, Stability) to decide how aggressively you can examine the patient without provoking a flare-up.',
        'steps': [
            {'step': 1, 'title': 'Subjective (S) — History, Body Chart & Red Flags', 'detail': 'Map pain distribution, aggravating/easing factors, 24-hour pattern, past surgical history, medications, and screen red flags.'},
            {'step': 2, 'title': 'Baseline Vitals & Observation', 'detail': 'Record HR, BP, RR, SpO2, general posture, facial distress, and assistive device usage.'},
            {'step': 3, 'title': 'Objective (O) — Screen, ROM, MMT, Neuro & Special Tests', 'detail': 'Execute clearing tests of adjacent joints, AROM/PROM, MMT, sensory/DTR neurological exam, and 2–3 clustered special tests.'},
            {'step': 4, 'title': 'Assessment (A) — Clinical Impression & Problem List', 'detail': 'Synthesize structural/functional diagnosis using WHO ICF impairments, activity limitations, and rehabilitation prognosis.'},
            {'step': 5, 'title': 'Plan (P) — SMART Goals & Informed Consent', 'detail': 'Define measurable short/long-term functional goals, home exercise program, precautions, and obtain patient consent under qualified supervision.'}
        ]
    },
    {
        'slug': 'rehab-techniques-neuro-cardio',
        'title': 'Neurological & Cardiopulmonary Rehabilitation Techniques',
        'category': 'Clinical Rehab',
        'clinical_area': 'Neuro & Cardiopulmonary Rehab Unit',
        'video_key': 'neuro_physio',
        'diagram_svg_key': 'rehab',
        'equipment_needed': 'Pulse oximeter, Incentive spirometer, Parallel bars, Transfer belt, Tilt table, Suction checklist',
        'indications': 'Acute/subacute stroke hemiplegia, spinal cord injury, post-CABG recovery, COPD airway clearance, ICU weaning mobility.',
        'contraindications': 'Acute GI bleed, unstable intracranial pressure (ICP >20 mmHg), acute pulmonary embolism, resting chest pain, hemodynamic instability.',
        'normal_values_reference': 'Stop Exercise Criteria: SBP drop >10 mmHg with workload, SpO2 <88%, Borg RPE >15/20 with angina, new arrhythmia',
        'clinical_notes': 'Monitor vitals continuously during acute neuro/cardio mobilization. In stroke rehab, emphasize weight-bearing through the affected side and functional task repetition.',
        'steps': [
            {'step': 1, 'title': 'Pre-Intervention Safety & Vitals Check', 'detail': 'Review ICU lines/tubes, recent lab values (Hb, Platelets, ABG), and baseline BP, HR, SpO2 before moving patient.'},
            {'step': 2, 'title': 'Airway Clearance (ACBT / Postural Drainage)', 'detail': 'Coach Breathing Control, 3–4 Thoracic Expansion breaths with inspiratory hold, and 1–2 controlled Huffs to mobilize secretions safely.'},
            {'step': 3, 'title': 'Neuro Facilitation & Bed Mobility Transitions', 'detail': 'Guide rolling toward affected/unaffected sides, supine-to-sit transfers with scapular protraction support, and symmetrical sitting balance.'},
            {'step': 4, 'title': 'Sit-to-Stand & Supported Ambulation', 'detail': 'Cue anterior weight shift ("nose over toes"), prevent knee hyperextension snap, and guard closely with gait belt.'},
            {'step': 5, 'title': 'Recovery Monitoring & Caregiver Training', 'detail': 'Verify heart rate and SpO2 return toward baseline within 3–5 minutes post-session and educate family on safe home transfers.'}
        ]
    },
    {
        'slug': 'clinical-case-studies-integrated',
        'title': 'Integrated BPT Clinical Case Studies (ACL, Stroke, Frozen Shoulder, COPD)',
        'category': 'Clinical Cases',
        'clinical_area': 'Senior Clinical Case Conference',
        'video_key': 'sports_physio',
        'diagram_svg_key': 'cases',
        'equipment_needed': 'Case charts, Functional outcome scales (WOMAC, Barthel, DASH, CAT), Assessment kit',
        'indications': 'Final-year BPT OSCE examination preparation, internship ward rounds, multidisciplinary clinical reasoning.',
        'contraindications': 'Never apply a textbook recipe blindly — tailor parameters to tissue healing stage, comorbidities, and physician surgical precautions.',
        'normal_values_reference': 'ACL RTS Limb Symmetry Index: >= 90% | Frozen Shoulder ER Goal: >= 45–60° | COPD 6MWT MCID: +30 meters',
        'clinical_notes': 'Work through all 4 flagship clinical cases below step-by-step. Remember that clinical decision-making on actual patients always requires licensed supervision.',
        'steps': [
            {'step': 1, 'title': 'Case A: Post-Op ACL Reconstruction (Week 2 vs Week 16)', 'detail': 'Week 2 focus: full terminal knee extension (0°), quadriceps setting, patellar glides, NWB/PWB gait; Week 16: progressive single-leg squat, jogging, neuromuscular landing control.'},
            {'step': 2, 'title': 'Case B: Acute Left MCA Ischemic Stroke (Right Hemiparesis)', 'detail': 'Early bed positioning to inhibit flexor synergy, glenohumeral subluxation support, trunk midline orientation, sit-to-stand weight bearing, and task-specific reach.'},
            {'step': 3, 'title': 'Case C: Stage 2 Adhesive Capsulitis (Frozen Shoulder)', 'detail': 'Capsular pattern ER > ABD > IR. Apply moist heat + Grade III inferior/posterior glides + sleeper/cross-body stretch + pendulum & pulley AROM.'},
            {'step': 4, 'title': 'Case D: Acute Exacerbation of COPD (Inpatient Ward)', 'detail': 'Pursed-lip breathing in forward-lean posture, ACBT + huffing airway clearance, energy conservation during ADLs, and graded corridor ambulation with SpO2 monitoring.'}
        ]
    }
]


# ------------------------------------------------------------------------------
# DOMAIN-SPECIFIC CLINICAL KNOWLEDGE INSERTS (DEEP NON-DUMMY CONTENT)
# ------------------------------------------------------------------------------
DOMAIN_DEEP_DETAILS = {
    'anatomy': {
        'structures': 'Osteology (clavicle, humerus, radius/ulna, femur, tibia/fibula, pelvis), synovial capsule mechanics, ligaments, neurovascular bundles (Brachial Plexus C5–T1, Lumbosacral Plexus L4–S3), and muscle origin-insertion-innervation-action (OIIA) profiles.',
        'params': 'Shoulder Abduction 0–180° (scapulohumeral rhythm 2:1 glenohumeral to scapulothoracic); Elbow Flexion 0–145°; Hip Flexion 0–120°; Knee Flexion 0–135°.',
        'case_pearl': 'Erb-Duchenne palsy (upper trunk C5–C6) yields the classic "waiter\'s tip" posture (arm adducted, medially rotated, forearm pronated), whereas radial nerve injury at the spiral groove causes wrist drop.',
        'viva_pearl': 'Be ready to demonstrate surface palpation of bony landmarks (acromion, coracoid, medial epicondyle, ASIS, greater trochanter, fibular head) and trace peripheral nerve distributions.'
    },
    'neuroanatomy': {
        'structures': 'Cerebral hemispheres (Precentral Motor Gyrus / Brodmann Area 4, Postcentral Sensory Cortex 3-1-2), Internal Capsule, Basal Ganglia, Brainstem (Midbrain, Pons, Medulla), Cerebellum, Spinal Cord ascending (DCML, Spinothalamic) & descending (Lateral Corticospinal) tracts, Circle of Willis.',
        'params': '12 Cranial Nerves (I–XII); 31 pairs of spinal nerves (8C, 12T, 5L, 5S, 1Co); Motor neuron decussation 85–90% at medullary pyramids; CSF volume ~150 mL.',
        'case_pearl': 'Middle Cerebral Artery (MCA) occlusion produces contralateral face & upper limb > lower limb hemiparesis + Broca/Wernicke aphasia (dominant hemisphere); ACA infarction selectively impairs contralateral lower limb control.',
        'viva_pearl': 'Distinguish Dorsal Column Medial Lemniscus (vibration, proprioception, fine touch — ipsilateral below medulla) from Anterolateral Spinothalamic Tract (pain & temperature — decussates within 1–2 spinal segments).'
    },
    'physiology': {
        'structures': 'Sarcolemma, T-tubules, Sarcoplasmic Reticulum (ryanodine receptors), Actin-Myosin cross-bridges (Troponin C-I-T complex), SA/AV Purkinje conduction system, Alveolar-Capillary membrane, Muscle Spindle (Ia/II afferents) & Golgi Tendon Organ (Ib afferents).',
        'params': 'Resting Membrane Potential -70 mV (neuron) / -90 mV (skeletal muscle); Cardiac Output ~5.0 L/min; Tidal Volume 500 mL; Vital Capacity ~4.5–4.8 L; Normal PaO2 80–100 mmHg, PaCO2 35–45 mmHg.',
        'case_pearl': 'Type I slow-twitch oxidative fibers resist fatigue during postural endurance, whereas Type IIb fast-twitch glycolytic fibers generate peak explosive torque during plyometrics and sprinting.',
        'viva_pearl': 'Trace Excitation-Contraction Coupling from ACh release at the NMJ -> end-plate potential -> T-tubule DHP-ryanodine Ca2+ release -> Troponin C binding -> ATP-dependent myosin power stroke.'
    },
    'biochemistry': {
        'structures': 'Cytosolic Glycolytic enzymes (Hexokinase, PFK-1, Pyruvate Kinase), Mitochondrial Krebs Cycle dehydrogenases, Electron Transport Chain (Complexes I–IV & ATP Synthase), Collagen Type I/II/III triple helix, Hydroxylation cofactors (Vitamin C, Fe2+), Vitamin D3 (1,25-(OH)2D3) calcium-phosphate homeostasis.',
        'params': 'Fasting Blood Glucose 70–99 mg/dL; Normal Blood pH 7.35–7.45; Serum Calcium 8.5–10.5 mg/dL; Net Aerobic Glucose ATP yield ~30–32 ATP vs Anaerobic Glycolysis 2 ATP + Lactate.',
        'case_pearl': 'Vitamin C (ascorbic acid) deficiency impairs prolyl/lysyl hydroxylation of tropocollagen, weakening ligament and surgical wound healing tensile strength; elevated CK-MM indicates skeletal muscle breakdown.',
        'viva_pearl': 'Know key rate-limiting enzymes: PFK-1 (glycolysis), Isocitrate dehydrogenase (TCA cycle), Carnitine Acyltransferase-I (beta-oxidation), and Cori cycle lactate recycling between active muscle and liver.'
    },
    'biomechanics': {
        'structures': 'Anatomical Lever systems (Class I balance e.g. atlanto-occipital; Class II force e.g. ankle plantarflexion; Class III speed/ROM e.g. biceps curl), Joint reaction forces, Screw-Home knee locking mechanism, Lumbo-Pelvic rhythm, Normal 8-phase human gait determinants.',
        'params': 'Body Center of Gravity anterior to S2 (~55% height); Patellofemoral joint reaction force ~0.5x BW walking -> 3–4x BW stair climbing -> 7–8x BW deep squatting; Gait Stance 60% / Swing 40%.',
        'case_pearl': 'According to the Concave-Convex Rule, restoring shoulder abduction requires an inferior glide of the convex humeral head on the concave glenoid fossa; Trendelenburg sign points to weak stance-side Gluteus Medius.',
        'viva_pearl': 'Always decompose muscle force vectors into rotary (perpendicular to bone) and stabilizing/distracting (parallel to bone) components at varying joint angles.'
    },
    'exercise_therapy': {
        'structures': 'Universal 360° Goniometer, Oxford Manual Muscle Testing (Grades 0–5), Contractile vs Inert end-feels, PNF Diagonals (D1/D2 Flexion & Extension), Hold-Relax / Contract-Relax autogenic & reciprocal inhibition, Open vs Closed Kinetic Chain loading.',
        'params': 'Static Stretch 15–30s x 3–4 reps; DeLorme PRE: 10 reps at 50%, 75%, 100% 10RM; Oxford PRE: reverse pyramid; Hydrotherapy buoyancy reduces weight-bearing (~50% at waist, ~90% at C7 immersion).',
        'case_pearl': 'Before labeling weakness as Grade 2 MMT, confirm full Passive ROM first so a tight joint capsule does not mask intact contractile force; match crutch height 2–3 fingerbreadths below axilla with 20°–30° elbow flexion.',
        'viva_pearl': 'Explain Cyriax Selective Tissue Tension Testing: Active & Passive painful/limited in same direction indicates inert/capsular pathology; resisted isometric pain indicates contractile lesion.'
    },
    'electrotherapy': {
        'structures': 'Melzack-Wall Gate Control Dorsal Horn interneuron, Interrupted Galvanic (pulse 10–100 ms for denervated muscle) vs Surged Faradic (0.1–1 ms for innervated muscle), Quadripolar Interferential 4000 Hz carrier crossing, Piezoelectric 1/3 MHz Ultrasound crystal, SWD 27.12 MHz condenser/inductothermy.',
        'params': 'Conventional TENS 80–120 Hz, 50–100 µs; Low-rate TENS 2–4 Hz, 200–250 µs; Ultrasound 1 MHz (deep 3–5 cm) vs 3 MHz (superficial 1–2 cm), intensity 0.5–1.5 W/cm²; SWD 27.12 MHz wavelength 11 meters.',
        'case_pearl': 'Prior to applying TENS, IFT, SWD, or Moist Heat, test sharp/dull or hot/cold skin sensation and rule out absolute contraindications (pacemaker, metal implants for SWD, active malignancy, DVT, pregnancy over abdomen).',
        'viva_pearl': 'Strength-Duration (SD) Curve plotting quantifies Rheobase (minimum mA at infinite duration) and Chronaxie (duration at 2x Rheobase); normal innervated curve lies flat/left, whereas complete denervation shifts up/right.'
    },
    'orthopaedics': {
        'structures': 'Wolff Law & Fracture Healing Phases (Hematoma -> Soft Callus -> Hard Callus -> Remodeling), Salter-Harris physeal classification, Cyriax Capsular Patterns, Meniscal vascular zones (Red-Red vs White-White), ACL/PCL/MCL/LCL knee stabilizers.',
        'params': 'Shoulder Capsular Pattern: ER > ABD > IR; Hip Capsular Pattern: IR > Flexion > ABD; Lachman ACL test at 20°–30° knee flexion; Posterior Hip Dislocation precautions (THR): avoid flexion >90°, adduction past midline, internal rotation.',
        'case_pearl': 'In Colles fracture (FOOSH distal radius dorsal tilt), early finger, elbow, and shoulder ROM prevents shoulder-hand syndrome (CRPS Type I) during cast immobilization.',
        'viva_pearl': 'Differentiate mechanical discogenic radiating pain (worse with lumbar flexion/sitting, positive SLR 30°–70°) from spinal canal stenosis (neurogenic claudication relieved by trunk flexion/shopping-cart posture).'
    },
    'neurology': {
        'structures': 'UMN (Spasticity, Hyperreflexia, Clonus, +Babinski) vs LMN (Flaccidity, Hyporeflexia, Fasciculations, Marked Atrophy), ASIA Impairment Scale (A–E) for SCI, Brunnstrom Recovery Stages (1–6), Bobath/NDT key points of control, Carr-Shepherd Motor Relearning Program, Modified Ashworth Scale (0–4).',
        'params': 'Normal Deep Tendon Reflexes: Biceps C5, Brachioradialis C6, Triceps C7, Patellar L3–L4, Achilles S1; Glasgow Coma Scale (3–15); Berg Balance Scale max 56 (score <45 indicates high fall risk).',
        'case_pearl': 'In acute Spinal Cord Injury above T6, sudden pounding headache, hypertension, and flushed skin signal Autonomic Dysreflexia — immediately sit the patient upright and check for kinked urinary catheter or tight clothing.',
        'viva_pearl': 'Contrast Task-Specific CIMT (retraining learned non-use in subacute/chronic stroke with partial wrist/finger extension) vs LSVT BIG amplitude cueing for hypokinesia in Parkinson disease.'
    },
    'cardiopulmonary': {
        'structures': 'Bronchopulmonary segments (10 Right, 8–10 Left), Diaphragm & Intercostal mechanics, Arterial Blood Gas (ABG) acid-base compensation, Postural Drainage gravity positions, ACBT (Breathing Control + Thoracic Expansion + FET Huffing), Phase I–IV Cardiac Rehabilitation.',
        'params': 'Normal ABG: pH 7.35–7.45, PaCO2 35–45 mmHg, HCO3- 22–26 mEq/L, SpO2 95–100% (COPD target 88–92%); Karvonen Target HR = [(HRmax - HRrest) x %Intensity] + HRrest; 6-Minute Walk Test MCID ~30 meters.',
        'case_pearl': 'Post-CABG sternotomy patients require strict 6–8 week sternal precautions (avoid bilateral asymmetrical upper-limb pushing/pulling >5 lbs; brace sternum with pillow when huffing/coughing).',
        'viva_pearl': 'Explain absolute termination criteria for cardiac/ICU exercise: drop in SBP >10 mmHg with rising workload, SpO2 <88%, angina, dizziness, or ischemic ST changes.'
    },
    'clinical_general': {
        'structures': 'WHO ICF Domains (Health Condition <-> Body Structure/Function, Activity, Participation + Environmental/Personal Factors), SINSS Clinical Reasoning Framework, SOAP Documentation, WHO CBR 5-Component Matrix, PICO & PEDro Appraisal Scale, Parametric vs Non-Parametric Biostatistics.',
        'params': 'Confidence Level 95% (alpha = 0.05); Statistical Power >= 80%; VAS/NPRS MCID ~2 points; PEDro quality score 0–10; Compulsory Rotatory BPT Internship ~6 months across Ortho, Neuro, ICU & Community wings.',
        'case_pearl': 'Statistical significance (p < 0.05) alone does not prove clinical utility — physiotherapists must confirm whether observed gains exceed the Minimal Clinically Important Difference (MCID) on validated functional outcome tools.',
        'viva_pearl': 'Structure every clinical case conference around ICF problem prioritization, informed consent, SMART measurable goals, red-flag screening, and qualified clinical supervision.'
    }
}


# ------------------------------------------------------------------------------
# RICH LESSON BUILDER & SEEDER
# ------------------------------------------------------------------------------
def _build_lesson_payload(subj_title, subj_code, unit_title, lesson_title, domain_key, is_prac=False):
    bank = DOMAIN_BANKS.get(domain_key, DOMAIN_BANKS['clinical_general'])
    deep = DOMAIN_DEEP_DETAILS.get(domain_key, DOMAIN_DEEP_DETAILS['clinical_general'])
    defs = bank['definitions']

    objectives = (
        f"<ul>"
        f"<li>Define the core anatomical, physiological, or clinical principles underlying <strong>{lesson_title}</strong> within {subj_title} ({subj_code}).</li>"
        f"<li>Correlate key structures ({deep['structures'][:110]}...) with standard physiotherapy examination findings.</li>"
        f"<li>Apply normal clinical reference parameters, safety precautions, and red-flag contraindications prior to intervention.</li>"
        f"<li>Synthesize university-exam answers, Viva explanations, and objective SOAP clinical reasoning.</li>"
        f"</ul>"
    )

    explanation = (
        f"<h4>1. Core Theoretical & Clinical Framework — {lesson_title}</h4>"
        f"<p><strong>{lesson_title}</strong> is a core topic of <strong>{subj_title} ({subj_code})</strong> under <em>{unit_title}</em>. "
        f"In Bachelor of Physiotherapy (BPT) education, mastering this concept links underlying medical science directly to differential clinical examination and functional rehabilitation.</p>"
        f"<h4>2. Key Anatomical / Physiological Elements & Clinical Parameters</h4>"
        f"<ul>"
        f"<li><strong>Primary Structures & Mechanisms:</strong> {deep['structures']}</li>"
        f"<li><strong>Reference Clinical Parameters:</strong> {deep['params']}</li>"
        f"<li><strong>Differential Clinical Reasoning:</strong> Separate primary structural/neurophysiological deficits from secondary compensations and document baseline metrics (ROM, Oxford MMT 0–5, VAS, or functional outcome indices) in SOAP notes.</li>"
        f"</ul>"
    )

    clinical_ex = (
        f"<strong>Clinical Correlation ({subj_code} — {lesson_title}):</strong> {deep['case_pearl']} "
        f"Before initiating intervention, perform subjective SINSS + red-flag screening, confirm stable baseline vitals, compare sides bilaterally, and progress from symptom control toward active task-specific rehabilitation."
    )

    practical_app = (
        f"<strong>Physiotherapy Lab & Ward Application ({lesson_title}):</strong> {deep['viva_pearl']} "
        f"<br><em>Clinical Safety Notice:</em> Educational materials and practical protocols are for academic training; assessment and hands-on intervention with actual patients must always be performed under qualified clinical supervision."
    )

    short_qs = [
        {'q': f'Define the clinical scope and anatomical/physiological basis of {lesson_title} in {subj_code}. (2 Marks)',
         'a': f'{lesson_title} involves {deep["structures"][:140]}... Essential parameters include {deep["params"][:100]}.'},
        {'q': f'Explain key clinical precautions, contraindications, and assessment steps for {lesson_title}. (5 Marks)',
         'a': f'1) Screen red flags & contraindications; 2) Verify baseline normal values ({deep["params"][:90]}); 3) Perform bilateral objective testing; 4) Apply Clinical Pearl: {deep["case_pearl"][:120]}'},
        {'q': f'Differentiate normal physiological presentation vs pathological findings in {lesson_title}. (5 Marks)',
         'a': f'Normal presentation demonstrates symmetrical alignment, intact neurovascular signs, and functional control; pathology manifests with pain provocation, altered mechanics, or abnormal grading ({deep["case_pearl"][:110]}).'}
    ]

    long_qs = [
        {'q': f'Discuss in detail the mechanisms, clinical assessment protocol, normal reference parameters, and physiotherapy management principles related to {lesson_title}. (10 Marks)',
         'outline': f'1) Definition & Core Structures ({deep["structures"][:90]}) (2M) -> 2) Pathomechanics / Physiology (3M) -> 3) Step-by-Step Clinical Evaluation & Reference Values ({deep["params"][:80]}) (2M) -> 4) Evidence-Based Rehab Progression & Contraindications (3M).'},
        {'q': f'Analyze clinical reasoning, WHO ICF problem mapping, and evidence-based rehabilitation planning for conditions involving {lesson_title}. (10 Marks)',
         'outline': f'Link Body Structure/Function -> Activity -> Participation; establish SMART goals; incorporate Case Reasoning: {deep["case_pearl"][:120]}.'}
    ]

    pyqs = [
        {'question': f'Write a detailed essay on {lesson_title}, emphasizing clinical examination and physiotherapy rehabilitation.', 'marks': '10 Marks', 'university': 'RGUHS / MUHS BPT University Pattern'},
        {'question': f'Write short notes on clinical parameters, precautions, and viva points in {lesson_title}.', 'marks': '5 Marks', 'university': 'KUHS / GGSIPU / UGC BPT Pattern'}
    ]

    revision = (
        f"<ul>"
        f"<li><strong>Structures to Master:</strong> {deep['structures']}</li>"
        f"<li><strong>High-Yield Numbers:</strong> {deep['params']}</li>"
        f"<li><strong>Clinical & Viva Pearl:</strong> {deep['viva_pearl']}</li>"
        f"</ul>"
    )

    return {
        'learning_objectives': objectives,
        'detailed_explanation': explanation,
        'important_definitions': json.dumps(defs, ensure_ascii=False),
        'clinical_examples': clinical_ex,
        'practical_applications': practical_app,
        'short_answer_questions': json.dumps(short_qs, ensure_ascii=False),
        'long_answer_questions': json.dumps(long_qs, ensure_ascii=False),
        'previous_exam_questions': json.dumps(pyqs, ensure_ascii=False),
        'revision_notes': revision,
        'mcqs': bank['mcqs'],
        'is_practical': is_prac,
    }


def seed_bpt_system(force_reset=False):
    """Seeds the complete BPT curriculum, subjects, units, lessons, quizzes, videos, and practicals."""
    if force_reset:
        BptQuiz.query.delete()
        BptVideoLecture.query.delete()
        BptLesson.query.delete()
        BptUnit.query.delete()
        BptSubject.query.delete()
        BptSemester.query.delete()
        BptAcademicYear.query.delete()
        BptPracticalModule.query.delete()
        db.session.commit()

    # Check if already seeded completely
    if BptSubject.query.count() >= len(SUBJECTS_BLUEPRINT) and BptPracticalModule.query.count() >= len(PRACTICAL_MODULES):
        return {
            'years': BptAcademicYear.query.count(),
            'semesters': BptSemester.query.count(),
            'subjects': BptSubject.query.count(),
            'units': BptUnit.query.count(),
            'lessons': BptLesson.query.count(),
            'videos': BptVideoLecture.query.count(),
            'practicals': BptPracticalModule.query.count(),
            'quizzes': BptQuiz.query.count(),
            'already_seeded': True
        }

    # 1. Seed Academic Years
    year_map = {}
    for y_num, title, subtitle, desc, credits in ACADEMIC_YEARS:
        yr = BptAcademicYear.query.filter_by(year_number=y_num).first()
        if not yr:
            yr = BptAcademicYear(
                year_number=y_num,
                title=title,
                subtitle=subtitle,
                description=desc,
                total_credits=credits
            )
            db.session.add(yr)
            db.session.flush()
        year_map[y_num] = yr

    # 2. Seed Semesters
    sem_map = {}
    for s_num, y_num, title, focus, univ_note in SEMESTERS:
        sem = BptSemester.query.filter_by(semester_number=s_num).first()
        if not sem:
            sem = BptSemester(
                academic_year_id=year_map[y_num].id,
                semester_number=s_num,
                title=title,
                focus_area=focus,
                university_note=univ_note
            )
            db.session.add(sem)
            db.session.flush()
        sem_map[s_num] = sem

    # 3. Seed All 34 Subjects, Units, Lessons, Quizzes & Verified Videos
    for (s_num, code, title, category, credits, th_h, pr_h, video_key, domain_key, intro, units_spec) in SUBJECTS_BLUEPRINT:
        existing_subj = BptSubject.query.filter_by(code=code).first()
        if existing_subj:
            continue

        vid_bundle = BptVideoService.get_videos_for_key(video_key)
        en_vids = vid_bundle.get('en', [])
        hi_vids = vid_bundle.get('hi', [])
        pl_en = (vid_bundle.get('playlists_en') or [None])[0]
        pl_hi = (vid_bundle.get('playlists_hi') or [None])[0]

        syllabus_lines = "\n".join(
            f"Unit {idx+1}: {u_t} — " + ", ".join(l_list)
            for idx, (u_t, l_list) in enumerate(units_spec)
        )

        subj = BptSubject(
            semester_id=sem_map[s_num].id,
            code=code,
            slug=_slugify(f"{code}-{title}"),
            title=title,
            category=category,
            credits=credits,
            theory_hours=th_h,
            practical_hours=pr_h,
            introduction=intro,
            syllabus_overview=syllabus_lines,
            university_curriculum_tags='UGC Allied Health (NCAHP), RGUHS, MUHS, KUHS, GGSIPU (Refer university ordinance for paper codes)',
            playlist_en_id=pl_en,
            playlist_hi_id=pl_hi,
            is_internship=(s_num == 9)
        )
        db.session.add(subj)
        db.session.flush()

        # Attach subject-level playlist video entries (English + Hindi)
        s_ord = 1
        for v in en_vids:
            db.session.add(BptVideoLecture(
                subject_id=subj.id,
                video_id=v['video_id'],
                title=v['title'],
                channel_name=v['channel'],
                duration=v.get('duration', ''),
                language='en',
                thumbnail_url=v['thumbnail_url'],
                embed_url=v['embed_url'],
                playlist_id=pl_en,
                source='curated_verified',
                is_verified=True,
                is_available=True,
                order_num=s_ord
            ))
            s_ord += 1
        for v in hi_vids:
            db.session.add(BptVideoLecture(
                subject_id=subj.id,
                video_id=v['video_id'],
                title=v['title'],
                channel_name=v['channel'],
                duration=v.get('duration', ''),
                language='hi',
                thumbnail_url=v['thumbnail_url'],
                embed_url=v['embed_url'],
                playlist_id=pl_hi,
                source='curated_verified',
                is_verified=True,
                is_available=True,
                order_num=s_ord
            ))
            s_ord += 1

        # Create Units & Lessons
        les_global_ord = 1
        for u_idx, (u_title, lesson_titles) in enumerate(units_spec, start=1):
            unit = BptUnit(
                subject_id=subj.id,
                unit_number=u_idx,
                title=u_title,
                overview=f"Detailed BPT academic unit covering {', '.join(lesson_titles)}.",
                learning_objectives=f"Master theoretical foundations, assessment criteria, and clinical correlations of {u_title}."
            )
            db.session.add(unit)
            db.session.flush()

            for l_idx, l_title in enumerate(lesson_titles):
                payload = _build_lesson_payload(
                    subj_title=title,
                    subj_code=code,
                    unit_title=u_title,
                    lesson_title=l_title,
                    domain_key=domain_key,
                    is_prac=(pr_h >= 60 and l_idx == len(lesson_titles) - 1)
                )
                lesson = BptLesson(
                    unit_id=unit.id,
                    order_num=les_global_ord,
                    title=l_title,
                    slug=_slugify(f"{code}-{l_title}")[:220],
                    duration_mins=25 + (les_global_ord * 3) % 20,
                    learning_objectives=payload['learning_objectives'],
                    detailed_explanation=payload['detailed_explanation'],
                    important_definitions=payload['important_definitions'],
                    clinical_examples=payload['clinical_examples'],
                    practical_applications=payload['practical_applications'],
                    short_answer_questions=payload['short_answer_questions'],
                    long_answer_questions=payload['long_answer_questions'],
                    previous_exam_questions=payload['previous_exam_questions'],
                    revision_notes=payload['revision_notes'],
                    is_practical=payload['is_practical']
                )
                db.session.add(lesson)
                db.session.flush()

                # Attach rotated English & Hindi verified videos so every lesson has distinct primary + bilingual options
                l_vids = []
                if en_vids:
                    for offset in range(len(en_vids)):
                        v = en_vids[(les_global_ord - 1 + offset) % len(en_vids)]
                        l_vids.append((v, 'en', pl_en))
                if hi_vids:
                    for offset in range(len(hi_vids)):
                        v = hi_vids[(les_global_ord - 1 + offset) % len(hi_vids)]
                        l_vids.append((v, 'hi', pl_hi))

                for v_ord, (v_dict, lg, pl_id) in enumerate(l_vids, start=1):
                    db.session.add(BptVideoLecture(
                        lesson_id=lesson.id,
                        video_id=v_dict['video_id'],
                        title=v_dict['title'],
                        channel_name=v_dict['channel'],
                        duration=v_dict.get('duration', ''),
                        language=lg,
                        thumbnail_url=v_dict['thumbnail_url'],
                        embed_url=v_dict['embed_url'],
                        playlist_id=pl_id,
                        source='curated_verified',
                        is_verified=True,
                        is_available=True,
                        order_num=v_ord
                    ))

                # Attach MCQs
                for q_ord, (q_txt, oa, ob, oc, od, corr, exp) in enumerate(payload['mcqs'], start=1):
                    db.session.add(BptQuiz(
                        lesson_id=lesson.id,
                        question=q_txt,
                        option_a=oa,
                        option_b=ob,
                        option_c=oc,
                        option_d=od,
                        correct_option=corr,
                        explanation=exp,
                        difficulty='University Exam',
                        order_num=q_ord
                    ))

                les_global_ord += 1

    # 4. Seed 10 Dedicated BPT Practical Modules
    for p_idx, pm in enumerate(PRACTICAL_MODULES, start=1):
        if BptPracticalModule.query.filter_by(slug=pm['slug']).first():
            continue
        mod = BptPracticalModule(
            slug=pm['slug'],
            title=pm['title'],
            category=pm['category'],
            clinical_area=pm['clinical_area'],
            safety_disclaimer=(
                "EDUCATIONAL DEMONSTRATION NOTICE: This practical module, step-by-step protocol, and video "
                "demonstration are strictly for BPT academic study and lab practice. Clinical assessment and "
                "therapeutic intervention on actual patients must always be performed under the direct supervision "
                "of a qualified, licensed physiotherapist or medical practitioner."
            ),
            indications=pm['indications'],
            contraindications=pm['contraindications'],
            equipment_needed=pm['equipment_needed'],
            step_by_step_protocol=json.dumps(pm['steps'], ensure_ascii=False),
            normal_values_reference=pm['normal_values_reference'],
            clinical_notes=pm['clinical_notes'],
            diagram_svg_key=pm['diagram_svg_key'],
            order_num=p_idx
        )
        db.session.add(mod)
        db.session.flush()

        bundle = BptVideoService.get_videos_for_key(pm['video_key'])
        p_ord = 1
        for lg in ('en', 'hi'):
            for v in bundle.get(lg, []):
                db.session.add(BptVideoLecture(
                    practical_id=mod.id,
                    video_id=v['video_id'],
                    title=v['title'],
                    channel_name=v['channel'],
                    duration=v.get('duration', ''),
                    language=lg,
                    thumbnail_url=v['thumbnail_url'],
                    embed_url=v['embed_url'],
                    source='curated_verified',
                    is_verified=True,
                    is_available=True,
                    order_num=p_ord
                ))
                p_ord += 1

    db.session.commit()
    return {
        'years': BptAcademicYear.query.count(),
        'semesters': BptSemester.query.count(),
        'subjects': BptSubject.query.count(),
        'units': BptUnit.query.count(),
        'lessons': BptLesson.query.count(),
        'videos': BptVideoLecture.query.count(),
        'practicals': BptPracticalModule.query.count(),
        'quizzes': BptQuiz.query.count(),
        'already_seeded': False
    }


def refresh_existing_lessons():
    """Safely updates lesson textual study material in place without touching student progress or IDs."""
    domain_by_code = {code: domain_key for (_, code, _, _, _, _, _, _, domain_key, _, _) in SUBJECTS_BLUEPRINT}
    updated = 0
    for subj in BptSubject.query.all():
        d_key = domain_by_code.get(subj.code, 'clinical_general')
        for unit in subj.units.all():
            for les in unit.lessons.all():
                payload = _build_lesson_payload(
                    subj_title=subj.title,
                    subj_code=subj.code,
                    unit_title=unit.title,
                    lesson_title=les.title,
                    domain_key=d_key,
                    is_prac=les.is_practical
                )
                les.learning_objectives = payload['learning_objectives']
                les.detailed_explanation = payload['detailed_explanation']
                les.important_definitions = payload['important_definitions']
                les.clinical_examples = payload['clinical_examples']
                les.practical_applications = payload['practical_applications']
                les.short_answer_questions = payload['short_answer_questions']
                les.long_answer_questions = payload['long_answer_questions']
                les.previous_exam_questions = payload['previous_exam_questions']
                les.revision_notes = payload['revision_notes']
                updated += 1
    db.session.commit()
    return updated


if __name__ == '__main__':
    from app import app
    with app.app_context():
        db.create_all()
        stats = seed_bpt_system(force_reset=False)
        refreshed = refresh_existing_lessons()
        print("BPT Curriculum Seeded/Refreshed Successfully:", stats, "Refreshed lessons:", refreshed)
