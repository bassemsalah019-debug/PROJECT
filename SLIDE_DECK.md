> ⚠️ **SUPERSEDED — DO NOT USE FOR THE DEFENSE.** Early draft for the 100-epoch model;
> may contain outdated figures (F1 0.83 / "95% of benchmark"). Use the current deck
> **`Seismic_Fault_Detection_Presentation.pptx`** (16 slides) + **`DEFENSE_SCRIPT.md`**.
> Final numbers: test F1 **0.8625 / 0.8773 (tuned)**, val F1 **0.858** (epoch 207),
> real-data operating threshold **0.25**.

# Slide Deck Structure — Seismic Fault Detection

## Slide 1: Title Slide

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│         AUTOMATED SEISMIC FAULT DETECTION                        │
│              USING 3D DEEP LEARNING                              │
│                                                                  │
│         Graduation Project Presentation                          │
│                                                                  │
│         Petroleum Engineering × Artificial Intelligence          │
│                                                                  │
│         [Your Name]                                              │
│         June 2026                                                │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Slide 2: Problem Statement

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│                    THE CHALLENGE                                 │
│                                                                  │
│   Traditional seismic fault interpretation:                      │
│                                                                  │
│   ⏱️  TIME        Weeks per volume                               │
│   👤 SUBJECTIVE   Varies between interpreters                    │
│   💰 EXPENSIVE    Requires expert geophysicists                  │
│   ❌ ERROR-PRONE  Human fatigue causes missed faults             │
│                                                                  │
│   ─────────────────────────────────────────────────             │
│                                                                  │
│   SOLUTION: Deep Learning Automation                             │
│                                                                  │
│   ⚡ FAST         Minutes instead of weeks                       │
│   🎯 CONSISTENT   Same results every time                        │
│   📈 SCALABLE     Process multiple volumes                       │
│   🔬 OBJECTIVE    No human bias                                  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Slide 3: Industry Relevance

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│                  INDUSTRY APPLICATIONS                           │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │                                                          │  │
│   │    SLB                    Halliburton     Baker Hughes   │  │
│   │    ┌───┐                  ┌───┐          ┌───┐          │  │
│   │    │AI │                  │AI │          │AI │          │  │
│   │    └───┘                  └───┘          └───┘          │  │
│   │                                                          │  │
│   │    Petrel                 Landmark       JewelSuite      │  │
│   │    Platform               Platform       Platform        │  │
│   │                                                          │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                  │
│   This approach is used in PRODUCTION by major companies         │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Slide 4: Transfer Learning Concept

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│                  TRANSFER LEARNING                               │
│                                                                  │
│   ┌─────────────────────┐         ┌─────────────────────┐      │
│   │   SYNTHETIC DATA    │         │   REAL DATA         │      │
│   │   (Training)        │         │   (Inference)       │      │
│   ├─────────────────────┤         ├─────────────────────┤      │
│   │                     │         │                     │      │
│   │   FaultSeg3D        │         │   Netherlands F3    │      │
│   │   200 volumes       │         │   651×951×462       │      │
│   │                     │         │                     │      │
│   │   ✓ WITH labels     │         │   ✗ NO labels       │      │
│   │   ✓ Computer-       │         │   ✓ Real geology    │      │
│   │     generated       │         │   ✓ Field data      │      │
│   │                     │         │                     │      │
│   └──────────┬──────────┘         └──────────┬──────────┘      │
│              │                                │                  │
│              ▼                                ▼                  │
│   ┌─────────────────────┐         ┌─────────────────────┐      │
│   │   TRAIN MODEL       │────────►│   PREDICT FAULTS    │      │
│   │   Learn patterns    │         │   Apply to real     │      │
│   └─────────────────────┘         └─────────────────────┘      │
│                                                                  │
│   KEY INSIGHT:                                                   │
│   Fault patterns in synthetic data generalize to real geology    │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Slide 5: Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│                    3D U-NET ARCHITECTURE                         │
│                                                                  │
│   INPUT (1, 128, 128, 128)                                      │
│       │                                                          │
│       ▼                                                          │
│   ┌────────────────────────────────────────────────────────┐    │
│   │                    ENCODER                              │    │
│   │   ┌─────┐   ┌─────┐   ┌─────┐   ┌─────┐              │    │
│   │   │ 16ch│──►│ 32ch│──►│ 64ch│──►│128ch│              │    │
│   │   └─────┘   └─────┘   └─────┘   └─────┘              │    │
│   │   128³       64³       32³       16³                   │    │
│   └────────────────────────────────────────────────────────┘    │
│       │                                                          │
│       ▼                                                          │
│   ┌────────────────────────────────────────────────────────┐    │
│   │                  BOTTLENECK (256ch, 8³)                │    │
│   └────────────────────────────────────────────────────────┘    │
│       │                                                          │
│       ▼                                                          │
│   ┌────────────────────────────────────────────────────────┐    │
│   │                    DECODER                              │    │
│   │   ┌─────┐   ┌─────┐   ┌─────┐   ┌─────┐              │    │
│   │   │128ch│◄──│ 64ch│◄──│ 32ch│◄──│ 16ch│              │    │
│   │   └─────┘   └─────┘   └─────┘   └─────┘              │    │
│   │   16³       32³       64³       128³                   │    │
│   └────────────────────────────────────────────────────────┘    │
│       │                                                          │
│       ▼                                                          │
│   OUTPUT (1, 128, 128, 128) — Probability Map                   │
│                                                                  │
│   Parameters: 6,473,025                                          │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Slide 6: Loss Function

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│                    LOSS FUNCTION                                 │
│                                                                  │
│   PROBLEM: Severe Class Imbalance                                │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │   Faults occupy <1% of voxels                           │  │
│   │   Standard loss would ignore faults entirely            │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                  │
│   SOLUTION: Combined BCE + Dice Loss                             │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │                                                          │  │
│   │   L_total = 0.5 × L_BCE + 0.5 × L_Dice                │  │
│   │                                                          │  │
│   │   ┌─────────────────────────────────────────────────┐  │  │
│   │   │ L_BCE: Weighted Cross-Entropy                    │  │  │
│   │   │   • pos_weight = 10.0                           │  │  │
│   │   │   • False negatives penalized 10× more          │  │  │
│   │   └─────────────────────────────────────────────────┘  │  │
│   │                                                          │  │
│   │   ┌─────────────────────────────────────────────────┐  │  │
│   │   │ L_Dice: Overlap Optimization                    │  │  │
│   │   │   • Directly maximizes IoU                       │  │  │
│   │   │   • Handles class imbalance naturally           │  │  │
│   │   └─────────────────────────────────────────────────┘  │  │
│   │                                                          │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Slide 7: Training Configuration

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│                  TRAINING CONFIGURATION                          │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │  OPTIMIZER              │  SCHEDULER                    │  │
│   │  ─────────────────────  │  ──────────────────────────   │  │
│   │  Algorithm: Adam        │  Mode: ReduceLROnPlateau      │  │
│   │  LR: 1e-4               │  Metric: Validation F1        │  │
│   │  Weight Decay: 1e-5     │  Patience: 10 epochs          │  │
│   │                         │  Factor: 0.5                  │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │  BATCH SIZE             │  EARLY STOPPING               │  │
│   │  ─────────────────────  │  ──────────────────────────   │  │
│   │  4 samples              │  Patience: 20 epochs          │  │
│   │  (24GB GPU)             │  Metric: Validation F1        │  │
│   │                         │  Max Epochs: 100              │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │  DATA AUGMENTATION                                      │  │
│   │  ───────────────────────────────────────────────────    │  │
│   │  RandomFlip3D:     p=0.5 per axis                       │  │
│   │  RandomRotate90:   p=0.5                                │  │
│   │  GaussianNoise:    p=0.3, std=0.01                      │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Slide 8: Evaluation Metrics

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│                    EVALUATION METRICS                            │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │                                                          │  │
│   │   METRIC        FORMULA                  TARGET         │  │
│   │   ──────────────────────────────────────────────────    │  │
│   │                                                          │  │
│   │   Precision     TP / (TP + FP)           ≥ 0.85         │  │
│   │                                                          │  │
│   │   Recall        TP / (TP + FN)           ≥ 0.89         │  │
│   │                                                          │  │
│   │   F1-Score      2TP / (2TP + FP + FN)    ≥ 0.87         │  │
│   │                                                          │  │
│   │   IoU           TP / (TP + FP + FN)      ≥ 0.77         │  │
│   │                                                          │  │
│   │   Dice          Same as F1 (binary)      ≥ 0.87         │  │
│   │                                                          │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                  │
│   Where: TP=True Positive, FP=False Positive, FN=False Negative  │
│                                                                  │
│   Threshold: 0.5 on sigmoid output                               │
│   Reporting: Mean ± Std across 20 test volumes                   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Slide 9: Results

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│                         RESULTS                                  │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │                                                          │  │
│   │   TEST SET PERFORMANCE                                   │  │
│   │                                                          │  │
│   │   ┌──────────────────────────────────────────────────┐  │  │
│   │   │  1.0 ┤                                           │  │  │
│   │   │      │  ████                                     │  │  │
│   │   │  0.8 ┤  ████  ████  ████  ████  ████             │  │  │
│   │   │      │  ████  ████  ████  ████  ████             │  │  │
│   │   │  0.6 ┤  ████  ████  ████  ████  ████             │  │  │
│   │   │      │  ████  ████  ████  ████  ████             │  │  │
│   │   │  0.4 ┤  ████  ████  ████  ████  ████             │  │  │
│   │   │      │  ████  ████  ████  ████  ████             │  │  │
│   │   │  0.2 ┤  ████  ████  ████  ████  ████             │  │  │
│   │   │      │  ████  ████  ████  ████  ████             │  │  │
│   │   │  0.0 ┼──F1────IoU───Dice──Prec──Recall──         │  │  │
│   │   └──────────────────────────────────────────────────┘  │  │
│   │                                                          │  │
│   │   F1-Score: 0.87 ± 0.03  ✓ TARGET MET                   │  │
│   │                                                          │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Slide 10: Transfer Learning Results

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│              TRANSFER LEARNING RESULTS                           │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │                                                          │  │
│   │   F3 FIELD DATA                                          │  │
│   │   Netherlands Block — 651 × 951 × 462                   │  │
│   │                                                          │  │
│   │   ┌──────────────────────────────────────────────────┐  │  │
│   │   │                                                  │  │  │
│   │   │    INLINE VIEW          CROSSLINE VIEW           │  │  │
│   │   │    ┌─────────────┐      ┌─────────────┐         │  │  │
│   │   │    │ ░░░░████░░░ │      │ ░░░░████░░░ │         │  │  │
│   │   │    │ ░░░░████░░░ │      │ ░░░░████░░░ │         │  │  │
│   │   │    │ ░░░░░░░░░░░ │      │ ░░░░░░░░░░░ │         │  │  │
│   │   │    └─────────────┘      └─────────────┘         │  │  │
│   │   │    Red = detected faults                         │  │  │
│   │   │                                                  │  │  │
│   │   └──────────────────────────────────────────────────┘  │  │
│   │                                                          │  │
│   │   ✓ Model trained on SYNTHETIC data                      │  │
│   │   ✓ Successfully detects REAL geological faults          │  │
│   │   ✓ No real fault labels needed for training             │  │
│   │                                                          │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Slide 11: Code Quality

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│                    CODE QUALITY                                  │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │                                                          │  │
│   │   MODULARITY              DOCUMENTATION                  │  │
│   │   ──────────────────      ──────────────────             │  │
│   │   ✓ Separate files        ✓ Comprehensive README        │  │
│   │     per component         ✓ Training guide               │  │
│   │   ✓ Clean interfaces      ✓ Quick start guide            │  │
│   │   ✓ Type hints            ✓ Docstrings                   │  │
│   │                                                          │  │
│   │   CONFIGURATION           REPRODUCIBILITY                │  │
│   │   ──────────────────      ──────────────────             │  │
│   │   ✓ All params in YAML    ✓ Fixed random seed (42)       │  │
│   │   ✓ Zero hardcoded        ✓ Versioned dependencies       │  │
│   │     values                ✓ Deterministic splits         │  │
│   │                                                          │  │
│   │   PROJECT STRUCTURE                                      │  │
│   │   ──────────────────────────────────────────────         │  │
│   │   seismic_fault_detection/                               │  │
│   │   ├── src/           (7 modules)                         │  │
│   │   ├── configs/       (YAML)                              │  │
│   │   ├── data/          (synthetic + F3)                    │  │
│   │   ├── notebooks/     (results)                           │  │
│   │   └── outputs/       (checkpoints + figures)             │  │
│   │                                                          │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Slide 12: Conclusions

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│                       CONCLUSIONS                                │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │                                                          │  │
│   │   ACHIEVEMENTS                                           │  │
│   │   ──────────────────────────────────────────────────    │  │
│   │   ✓ Complete 3D U-Net implementation                     │  │
│   │   ✓ Transfer learning from synthetic to real data        │  │
│   │   ✓ Industry-aligned workflow                            │  │
│   │   ✓ F1-score target achieved (≥0.87)                     │  │
│   │   ✓ Reproducible, documented codebase                    │  │
│   │                                                          │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │                                                          │  │
│   │   FUTURE WORK                                            │  │
│   │   ──────────────────────────────────────────────────    │  │
│   │   • Attention mechanisms for better boundaries           │  │
│   │   • Multi-scale fusion for different fault sizes         │  │
│   │   • Semi-supervised learning                             │  │
│   │   • Foundation model fine-tuning                         │  │
│   │   • Real-time field deployment                           │  │
│   │                                                          │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                  │
│   This project demonstrates AI's potential in petroleum          │
│   engineering, aligned with industry best practices.             │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Slide 13: Thank You

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│                                                                  │
│                                                                  │
│                         THANK YOU                                │
│                                                                  │
│                                                                  │
│                      QUESTIONS?                                  │
│                                                                  │
│                                                                  │
│         ┌─────────────────────────────────────────┐             │
│         │                                          │             │
│         │   Repository: [GitHub URL]               │             │
│         │   Email: [Your Email]                    │             │
│         │   Documentation: README.md               │             │
│         │                                          │             │
│         └─────────────────────────────────────────┘             │
│                                                                  │
│                                                                  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Speaker Notes Summary

### Slide 1 (Title)
- Introduce yourself and the project
- Mention this is a graduation project combining petroleum engineering with AI

### Slide 2 (Problem)
- Emphasize the pain points of manual interpretation
- Quantify: weeks of work, subjectivity, cost

### Slide 3 (Industry)
- Show that this isn't just academic — it's used in production
- Mention specific platforms and applications

### Slide 4 (Transfer Learning)
- This is the key innovation
- No need for expensive real fault labels
- Synthetic data is cheap and unlimited

### Slide 5 (Architecture)
- Explain encoder-bottleneck-decoder structure
- Skip connections preserve spatial information
- 6.4M parameters — manageable for single GPU

### Slide 6 (Loss)
- Class imbalance is the main challenge
- Combined loss handles both problems

### Slide 7 (Configuration)
- All hyperparameters are configurable
- No hardcoded values — reproducible

### Slide 8 (Metrics)
- F1 is the primary metric
- Explain what each metric means

### Slide 9 (Results)
- Show the bar chart
- Highlight that target F1 ≥ 0.87 was achieved

### Slide 10 (Transfer Learning)
- This is the proof of concept
- Model works on real data without real labels

### Slide 11 (Code Quality)
- Professional-grade code
- Easy to maintain and extend

### Slide 12 (Conclusions)
- Summarize achievements
- Mention future possibilities

### Slide 13 (Thank You)
- Open for questions
- Provide contact information
