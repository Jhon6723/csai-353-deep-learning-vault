#import "common/lib/contentBox.typ": contentBox
#import "common/lib/slideLayouts.typ": theme, mainTitle, layoutA, layoutATwoCols, layoutATwoColsWithTitle, layoutBTwoCols, layoutC, layoutCTwoColsWithTitle, layoutDTwoCols

#mainTitle(
  title: "Albion Online AI Advisor",
  subtitle: "Your Personal In-Game Assistant",
  content: [
    #v(60pt)
    #contentBox(
      fill: luma(150, 30%),
      text(
        fill: white,
        size: 20pt,
        [
          An *AI-powered advisor* that answers your Albion Online questions instantly — \
          from text queries to screenshot analysis of your gear.
        ],
      ),
    )
  ],
)

#layoutC(
  title: "The Problem: Information Overload",
  content: [
    #set text(size: 22pt)
    *Albion Online* is a complex sandbox MMORPG with a player-driven economy. Players waste hours searching for answers:

    #v(16pt)
    #grid(
      columns: (1fr, 1fr),
      gutter: 24pt,
      [
        #text(fill: rgb("#c0392b"), weight: "bold", size: 24pt)[Without AI Advisor]
        #v(8pt)
        - Browse wikis for build guides
        - Check Discord/Reddit for advice
        - Manually compare prices across 7 cities
        - Guess if your gear is cost-effective
        - Trial-and-error with expensive items
      ],
      [
        #text(fill: rgb("#27ae60"), weight: "bold", size: 24pt)[With AI Advisor]
        #v(8pt)
        - Ask naturally: "Best PvP build for solo?"
        - Get instant, accurate answers
        - See live market prices automatically
        - Upload screenshots for gear analysis
        - Make informed decisions instantly
      ],
    )
  ],
)

#layoutC(
  title: "What the AI Advisor Can Do",
  content: [
    #set text(size: 20pt)
    #grid(
      columns: (1fr, 1fr),
      gutter: 20pt,
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"), size: 22pt)[Text Questions]
        #v(8pt)
        - "What weapon is best for solo PvP?"
        - "How do I craft a T6 Battleaxe?"
        - "Where can I find ore resources?"
        - "What is the cheapest city for my build?"
        #v(8pt)
        *Instant answers with current market data*
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"), size: 22pt)[Screenshot Analysis]
        #v(8pt)
        - Upload your gear screenshot
        - AI identifies all items automatically
        - Fetches current market prices
        - Evaluates cost-efficiency
        - Suggests cheaper alternatives
      ],
    )

    #v(20pt)
    #contentBox(
      fill: luma(0%, 72.6%),
      text(fill: white, size: 18pt)[
        *Example*: Upload a screenshot of your PvP build → AI identifies your T7 Battleaxe, T6 Armor, etc. → \
        Shows you could save 50,000 silver by buying in Martlock instead of Caerleon.
      ]
    )
  ],
)

#layoutC(
  title: "Key Benefits for Players",
  content: [
    #set text(size: 22pt)
    #grid(
      columns: (1fr, 1fr, 1fr),
      gutter: 16pt,
      [
        #text(weight: "bold", fill: rgb("#27ae60"))[Save Time]
        #v(6pt)
        No more browsing wikis or Discord. Get answers in seconds, not minutes.
      ],
      [
        #text(weight: "bold", fill: rgb("#27ae60"))[Save Money]
        #v(6pt)
        Live market data shows cheapest cities. Optimize your build costs.
      ],
      [
        #text(weight: "bold", fill: rgb("#27ae60"))[Play Smarter]
        #v(6pt)
        Data-driven decisions on builds, crafting, and resource gathering.
      ],
    )

    #v(24pt)
    #grid(
      columns: (1fr, 1fr, 1fr),
      gutter: 16pt,
      [
        #text(weight: "bold", fill: rgb("#27ae60"))[Safe & Trusted]
        #v(6pt)
        AI only answers based on verified game data. No made-up information.
      ],
      [
        #text(weight: "bold", fill: rgb("#27ae60"))[Always Available]
        #v(6pt)
        Web interface works 24/7. No waiting for community responses.
      ],
      [
        #text(weight: "bold", fill: rgb("#27ae60"))[Your History]
        #v(6pt)
        Conversations saved. Return anytime to review past advice.
      ],
    )
  ],
)

#layoutC(
  title: "How It Works: Simple & Fast",
  content: [
    #set text(size: 22pt)
    #align(center)[
      #v(20pt)
      #text(size: 26pt, weight: "bold", fill: rgb("#1a1a6e"))[Three Easy Steps]
      #v(30pt)
    ]

    #grid(
      columns: (1fr, 1fr, 1fr),
      gutter: 20pt,
      [
        #align(center)[
          #text(size: 36pt, fill: rgb("#2980b9"))[1]
          #v(8pt)
          #text(weight: "bold", size: 20pt)[Ask or Upload]
          #v(6pt)
          Type a question or upload a screenshot of your gear
        ]
      ],
      [
        #align(center)[
          #text(size: 36pt, fill: rgb("#2980b9"))[2]
          #v(8pt)
          #text(weight: "bold", size: 20pt)[AI Analyzes]
          #v(6pt)
          System searches wiki knowledge and live market prices
        ]
      ],
      [
        #align(center)[
          #text(size: 36pt, fill: rgb("#2980b9"))[3]
          #v(8pt)
          #text(weight: "bold", size: 20pt)[Get Answer]
          #v(6pt)
          Receive instant response with actionable advice
        ]
      ],
    )
  ],
)

#layoutC(
  title: "Live Demo",
  content: [
    #set text(size: 24pt)
    #align(center)[
      #v(25pt)
      #text(weight: "bold", fill: rgb("#1a1a6e"), size: 36pt)[See It In Action]
      #v(40pt)
      
      #text(size: 22pt)[1. Text: "Best solo PvP build for Roads of Avalon?"]
      #v(12pt)
      #text(size: 22pt)[2. Upload: Screenshot of inventory → General analysis]
      #v(12pt)
      #text(size: 22pt)[3. Upload: Build screenshot → Cost analysis with prices]
      #v(12pt)
      #text(size: 22pt)[4. Show: Conversation history & settings]
      #v(50pt)
      
      #text(fill: rgb("#2980b9"), size: 18pt)[
        Access: http://localhost:5173
      ]
    ]
  ],
)

#layoutC(
  title: "What Makes This Different",
  content: [
    #set text(size: 20pt)
    #grid(
      columns: (1fr, 1fr),
      gutter: 24pt,
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"), size: 22pt)[Not Just ChatGPT]
        #v(8pt)
        Generic AI doesn't know Albion's current market prices or latest meta. Our advisor combines:
        - Official wiki knowledge
        - Real-time market data from the game API
        - Domain-specific safety checks
        #v(8pt)
        *Answers are based on actual game data, not guesses.*
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"), size: 22pt)[Vision-Powered]
        #v(8pt)
        No other tool lets you upload screenshots for instant analysis:
        - Identify gear automatically
        - Check market prices for each item
        - Evaluate total build cost
        - Suggest optimizations
        #v(8pt)
        *Screenshot analysis saves 10+ minutes per build check.*
      ],
    )
  ],
)

#layoutC(
  title: "Roadmap: What's Next",
  content: [
    #set text(size: 21pt)
    #grid(
      columns: (1fr, 1fr),
      gutter: 20pt,
      [
        #text(weight: "bold", fill: rgb("#2980b9"))[Coming Soon]
        - Voice questions (speak instead of type)
        - Mobile app for iOS/Android
        - Share builds with friends
        - Price drop alerts for wishlist items
      ],
      [
        #text(weight: "bold", fill: rgb("#2980b9"))[Future Vision]
        - Guild management tools
        - Territory battle analysis
        - Economic trend predictions
        - Integration with Albion's official API
      ],
    )
  ],
)

#layoutC(
  title: "Questions?",
  content: [
    #v(40pt)
    #align(center)[
      #text(size: 28pt, weight: "bold", fill: rgb("#1a1a6e"))[Thank You]
      #v(30pt)
      
      #text(size: 22pt)[Try the AI Advisor today]
      #v(16pt)
      #text(size: 20pt, fill: rgb("#2980b9"))[http://localhost:5173]
      #v(40pt)
      
      #text(size: 18pt, fill: rgb("#555555"))[
        Jhon Rivera \
        jhon.rivera\@jala.university \
        CSAI-353 Deep Learning & Generative AI
      ]
    ]
  ],
)
