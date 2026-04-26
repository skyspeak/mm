import os

templates_dir = 'templates'
output_file = 'meme_list.md'

# Dictionary mapping folder names to (description, use_case)
meme_info = {
    '3hd': ('A three-headed dragon with two serious heads and one goofy head.', 'Best used when comparing three things where one is noticeably less serious or competent than the others.'),
    'aag': ('A man with wild hair holding his hands up, famously known for blaming things on aliens.', 'Best used when proposing an absurd, outlandish, or conspiracy-theory explanation for a problem.'),
    'ackbar': ('Admiral Ackbar from Star Wars saying "It\'s a trap!".', 'Best used to warn others about a deceptive situation, tricky code, or a bait-and-switch.'),
    'afraid': ('Andy Dwyer from Parks and Rec saying he is too afraid to ask.', 'Best used when you don\'t understand something that everyone else seems to know, but you feel it\'s too late to ask.'),
    'agnes': ('Agnes from Despicable Me holding her breath or looking intense.', 'Best used to express overwhelming anticipation, excitement, or holding back strong emotions.'),
    'aint-got-time': ('Sweet Brown saying "Ain\'t nobody got time for that".', 'Best used when dismissing a tedious, overly complex, or unnecessary task.'),
    'ams': ('An awkward looking monkey puppet looking away.', 'Best used to express awkwardness, guilt, or trying to avoid eye contact in an uncomfortable situation.'),
    'ants': ('Archer saying "Do you want ants? Because that\'s how you get ants".', 'Best used to point out the negative, inevitable consequences of a careless action (like bad coding practices).'),
    'apcr': ('A person looking confused or processing complex information.', 'Best used when trying to understand a convoluted explanation or poorly written code.'),
    'astronaut': ('Two astronauts in space, one holding a gun to the other\'s back ("Always has been").', 'Best used to reveal a surprising truth that has actually been the case all along.'),
    'atis': ('A dog sitting in a room on fire saying "This is fine".', 'Best used to express denial or forced calmness in the face of a disastrous situation (like production being down).'),
    'away': ('A person or character walking away or ignoring something.', 'Best used when abandoning a hopeless situation or refusing to deal with a problem.'),
    'awesome': ('The Socially Awesome Penguin.', 'Best used to share a personal success, smooth social interaction, or a great achievement.'),
    'awesome-awkward': ('Socially Awesome to Socially Awkward Penguin.', 'Best used when a situation starts out great but quickly turns embarrassing or awkward.'),
    'awkward': ('The Socially Awkward Penguin.', 'Best used to share a relatable, embarrassing, or uncomfortable social interaction.'),
    'awkward-awesome': ('Socially Awkward to Socially Awesome Penguin.', 'Best used when an embarrassing situation unexpectedly turns into a win.'),
    'bad': ('A character looking disappointed or stating something is bad.', 'Best used to bluntly state that a decision, idea, or situation is terrible.'),
    'badchoice': ('The "Milk was a bad choice" guy from Anchorman.', 'Best used to express immediate regret after making a poor decision.'),
    'balloon': ('A person happily holding a balloon before being grabbed by a monster.', 'Best used to show a positive situation being abruptly ruined by an unexpected problem.'),
    'bd': ('Butthurt Dweller / Gordo looking upset.', 'Best used to mock someone who is overly sensitive or unreasonably upset about a minor issue.'),
    'because': ('A character stating "Because X".', 'Best used to provide a simple, often humorous or dismissive justification for an action.'),
    'bender': ('Bender from Futurama saying "I\'ll make my own X, with blackjack and hookers".', 'Best used when rejecting an existing solution in favor of building your own (often unnecessary) custom version.'),
    'bihw': ('A character looking intently or suspiciously.', 'Best used to express skepticism or deep focus on a specific detail.'),
    'bilbo': ('Bilbo Baggins looking old and scary or saying "After all, why not?".', 'Best used when justifying a selfish or questionable decision.'),
    'biw': ('A baby looking triumphant with a fist pump (Success Kid).', 'Best used to celebrate a small but satisfying victory or stroke of good luck.'),
    'blb': ('Bad Luck Brian, a blonde teenager in a sweater vest.', 'Best used to describe a situation where someone experiences incredibly unfortunate or ironic bad luck.'),
    'boat': ('A cat reading a newspaper saying "I should buy a boat".', 'Best used when coming to a sudden, often expensive or ambitious realization or life goal.'),
    'bongo': ('Bongo Cat hitting a table or instruments.', 'Best used to express enthusiasm, rhythmic actions, or mindlessly mashing the keyboard.'),
    'both': ('The "Why not both?" girl from the Old El Paso commercial.', 'Best used when presented with two good options and suggesting that choosing both is the best path.'),
    'box': ('A character looking inside a box.', 'Best used to express disappointment or surprise at the contents of something.'),
    'bs': ('A character calling "Bullshit".', 'Best used to call out a lie, false claim, or unbelievable statement.'),
    'bus': ('A bus hitting a person or another vehicle.', 'Best used to illustrate a sudden, catastrophic interruption or failure.'),
    'buzz': ('Buzz Lightyear gesturing to Woody ("X, X everywhere").', 'Best used to point out the overwhelming abundance of a specific thing in a given situation.'),
    'cake': ('A character looking at a cake or stating "The cake is a lie".', 'Best used to point out a false promise or a deceptive reward.'),
    'captain': ('Captain Phillips saying "Look at me, I am the captain now".', 'Best used when taking control of a situation or asserting dominance over a system.'),
    'captain-america': ('Captain America in an elevator about to fight, or telling a dad joke.', 'Best used for delivering a terrible pun or dad joke right before a predictable backlash.'),
    'cb': ('Confession Bear looking sad.', 'Best used to admit to a controversial, embarrassing, or taboo secret.'),
    'cbb': ('A character looking confused or baffled.', 'Best used to express total incomprehension of a situation or statement.'),
    'cbg': ('Comic Book Guy from The Simpsons saying "Worst X ever".', 'Best used to heavily criticize something as the absolute worst example of its kind.'),
    'center': ('A character standing in the center of a chaotic scene.', 'Best used to show feeling overwhelmed or surrounded by chaos.'),
    'ch': ('Captain Hindsight saying "If you wanted X, you should have Y".', 'Best used to point out an obvious mistake after the fact, offering unhelpful retrospective advice.'),
    'chair': ('A character throwing a chair or causing destruction.', 'Best used to express extreme frustration, rage, or a destructive reaction to bad news.'),
    'cheems': ('Cheems the Doge looking awkward or submissive.', 'Best used to represent weakness, anxiety, or the inferior side of a comparison.'),
    'chosen': ('Anakin Skywalker being told "You were the chosen one!".', 'Best used to express deep disappointment in something or someone that was supposed to be great but failed.'),
    'cmm': ('Steven Crowder sitting at a desk saying "Change My Mind".', 'Best used to state a controversial or strong opinion and challenge others to debate it.'),
    'country': ('A character looking patriotic or stating something about a country.', 'Best used to express strong, often stereotypical nationalistic sentiments.'),
    'crazypills': ('Mugatu from Zoolander saying "I feel like I\'m taking crazy pills!".', 'Best used when you are the only one noticing an obvious problem or absurdity that everyone else is ignoring.'),
    'crow': ('A crow being interrupted by a larger, louder bird.', 'Best used to show a reasonable statement or person being drowned out by an obnoxious, louder entity.'),
    'cryingfloor': ('A character lying on the floor crying.', 'Best used to express absolute despair, defeat, or dramatic sadness.'),
    'db': ('A character looking doubtful or suspicious.', 'Best used to express skepticism about a claim.'),
    'dbg': ('A character looking disgusted or repulsed.', 'Best used to react to something gross, terrible, or highly unappealing.'),
    'dg': ('Disaster Girl smiling devilishly in front of a burning house.', 'Best used to imply that you intentionally caused a disaster or are secretly enjoying the chaos.'),
    'disastergirl': ('Disaster Girl smiling devilishly in front of a burning house.', 'Best used to imply that you intentionally caused a disaster or are secretly enjoying the chaos.'),
    'dodgson': ('Dennis Nedry from Jurassic Park saying "See? Nobody cares".', 'Best used to dismiss someone who is making a big deal out of something unimportant.'),
    'doge': ('A Shiba Inu dog with internal monologue in Comic Sans.', 'Best used to express simple, naive, or ironic thoughts using broken English (e.g., "much wow", "very code").'),
    'dragon': ('A dragon looking fierce or hoarding treasure.', 'Best used to represent a powerful, intimidating obstacle or someone fiercely protecting their assets.'),
    'drake': ('Drake rejecting one thing and approving of another.', 'Best used to show a strong preference for one option over another, often choosing a worse or lazier alternative.'),
    'drowning': ('A person drowning while someone high-fives them instead of helping.', 'Best used to illustrate a situation where someone offers completely useless support during a crisis.'),
    'drunk': ('A character who is visibly intoxicated.', 'Best used to excuse poor decisions, bad code, or nonsensical statements due to being "drunk" or tired.'),
    'ds': ('A character looking deeply shocked or scarred.', 'Best used to express profound trauma or realization of a terrible truth.'),
    'dsm': ('A character looking smug or satisfied.', 'Best used to express unearned confidence or smug satisfaction.'),
    'dwight': ('Dwight Schrute from The Office stating "False.".', 'Best used to pedantically correct a common misconception or technically inaccurate statement.'),
    'elf': ('Buddy the Elf looking excited.', 'Best used to express pure, unadulterated excitement or naive joy.'),
    'elmo': ('Elmo raising his hands in front of a massive fire (Hellmo).', 'Best used to express chaotic delight or embracing the destruction of a system or project.'),
    'ermg': ('Ermahgerd girl holding books with a retainer.', 'Best used to express excessive, lisping excitement over something nerdy or specific.'),
    'exit': ('A car sharply swerving onto a highway exit ramp.', 'Best used to show a sudden, drastic change in direction to avoid a responsibility or take a tempting shortcut.'),
    'fa': ('Forever Alone guy face.', 'Best used to express loneliness, isolation, or having no friends.'),
    'facepalm': ('Captain Picard or another character slapping their face with their hand.', 'Best used to express deep disappointment, frustration, or secondhand embarrassment at sheer stupidity.'),
    'fbf': ('Foul Bachelor Frog.', 'Best used to share gross, lazy, or unhygienic habits of a single person.'),
    'feelsgood': ('Pepe the Frog or another character looking extremely satisfied.', 'Best used to express the pure physical or emotional satisfaction of a specific action.'),
    'fetch': ('Regina George saying "Stop trying to make fetch happen".', 'Best used to tell someone to give up on forcing an unpopular idea, trend, or technology.'),
    'fine': ('A dog sitting in a room on fire saying "This is fine".', 'Best used to express denial or forced calmness in the face of a disastrous situation (like production being down).'),
    'firsttry': ('A character celebrating a successful first attempt.', 'Best used to boast about getting something right on the very first try (often ironically).'),
    'fmr': ('A character looking frustrated or angry.', 'Best used to express intense annoyance or anger at a situation.'),
    'friends': ('Phoebe teaching Joey to repeat a simple sentence, which he messes up at the end.', 'Best used to illustrate a situation where someone completely fails to understand a simple concept despite clear instructions.'),
    'fry': ('Futurama Fry squinting his eyes ("Not sure if X or Y").', 'Best used when you are uncertain about the true nature of a situation, person, or piece of code.'),
    'fwp': ('A woman crying dramatically (First World Problems).', 'Best used to complain about a trivial inconvenience that only exists because of a privileged lifestyle.'),
    'gandalf': ('Gandalf looking confused ("I have no memory of this place").', 'Best used when returning to an old project or codebase and having absolutely no idea how it works.'),
    'gb': ('A character looking glorious or triumphant.', 'Best used to celebrate a majestic or incredibly successful moment.'),
    'gears': ('Peter Griffin saying "You know what really grinds my gears?".', 'Best used to introduce a specific, highly irritating pet peeve.'),
    'genie': ('A genie granting a wish.', 'Best used to illustrate a situation where you get what you asked for, but with unintended consequences.'),
    'ggg': ('Good Guy Greg smoking a joint and smiling.', 'Best used to describe someone who does a genuinely kind, considerate, or selfless act.'),
    'glasses': ('A character putting on or taking off glasses dramatically.', 'Best used to show a sudden realization or taking a closer, serious look at something.'),
    'gone': ('A character disappearing or stating something is gone.', 'Best used to express that something has completely vanished or been destroyed.'),
    'grave': ('A person posing happily next to a grave.', 'Best used to show disrespect, victory, or outliving an enemy, competitor, or deprecated technology.'),
    'gru': ('Gru presenting a plan with a flipchart, where the last step is a terrible surprise.', 'Best used to illustrate a plan that sounds great until a sudden, catastrophic flaw is revealed.'),
    'grumpycat': ('Grumpy Cat looking displeased.', 'Best used to express a flat, uncompromising "No" or general disdain for everything.'),
    'hagrid': ('Hagrid saying "I should not have said that".', 'Best used to express immediate regret after accidentally revealing a secret or saying something stupid.'),
    'handshake': ('Two muscular arms clasping hands in an epic handshake.', 'Best used to show two very different groups or concepts uniting over a shared interest or common ground.'),
    'happening': ('Ron Paul waving his hands ("It\'s happening!").', 'Best used to express extreme panic or excitement when a long-awaited event finally occurs.'),
    'harold': ('Hide the Pain Harold smiling with sad eyes.', 'Best used to express forced happiness while internally suffering or dealing with a painful situation.'),
    'headaches': ('A diagram showing types of headaches, with the last one covering the whole head.', 'Best used to illustrate the extreme mental pain caused by a specific, highly frustrating situation.'),
    'hipster': ('A hipster character looking pretentious.', 'Best used to mock pretentious, overly obscure, or mainstream-hating behavior.'),
    'home': ('A character looking longingly at a home or stating they want to go home.', 'Best used to express a desire to leave an uncomfortable situation and return to safety.'),
    'icanhas': ('The original I Can Has Cheezburger cat.', 'Best used to politely or childishly ask for something you want.'),
    'imsorry': ('A character apologizing profusely.', 'Best used to express deep, often sarcastic or exaggerated regret.'),
    'inigo': ('Inigo Montoya saying "You keep using that word. I do not think it means what you think it means".', 'Best used to call out someone who is incorrectly using a specific term or buzzword.'),
    'interesting': ('The Most Interesting Man in the World ("I don\'t always X, but when I do, I Y").', 'Best used to describe a rare but significant habit or action.'),
    'ive': ('A character stating "I\'ve made a huge mistake".', 'Best used to express immediate realization of a catastrophic error.'),
    'iw': ('Insanity Wolf.', 'Best used to suggest an absolutely unhinged, aggressive, or psychotic solution to a problem.'),
    'jd': ('A character looking judgmental or dismissive.', 'Best used to express harsh judgment or disapproval of someone\'s actions.'),
    'jetpack': ('A character flying away on a jetpack ("Nothing to do here").', 'Best used when abruptly leaving an awkward, dangerous, or hopeless situation.'),
    'joker': ('The Joker saying "And everyone loses their minds".', 'Best used to point out the hypocrisy of how people react calmly to one thing but panic over a similar thing.'),
    'jw': ('A character looking weary or exhausted.', 'Best used to express deep fatigue or burnout from a difficult task.'),
    'keanu': ('Keanu Reeves looking stunned (Conspiracy Keanu).', 'Best used to propose a mind-blowing, paranoid, or absurd realization about the world.'),
    'kermit': ('Kermit the Frog sipping tea ("But that\'s none of my business").', 'Best used to drop a harsh truth or passive-aggressive observation and then pretend to stay out of the drama.'),
    'khaby-lame': ('Khaby Lame gesturing with his hands with a deadpan expression.', 'Best used to point out an obvious, simple solution to someone who is overcomplicating a task.'),
    'kk': ('A character looking knowing or winking.', 'Best used to express a shared secret or a knowing acknowledgment of a situation.'),
    'kombucha': ('Kombucha Girl looking disgusted, then intrigued.', 'Best used to show a sudden change of heart from rejecting an idea to considering that it might actually be good.'),
    'kramer': ('Kramer from Seinfeld bursting through a door.', 'Best used to illustrate a sudden, chaotic, and unannounced entrance or interruption.'),
    'leo': ('Leonardo DiCaprio pointing at the TV screen.', 'Best used when you suddenly recognize a reference, a piece of your own code, or a familiar face in media.'),
    'light': ('A character looking at a bright light or having an epiphany.', 'Best used to express a sudden moment of clarity or a brilliant idea.'),
    'live': ('Bill O\'Reilly stating "We\'ll do it live!".', 'Best used when abandoning preparation and recklessly improvising a solution or presentation.'),
    'll': ('A character laughing loudly or hysterically.', 'Best used to express uncontrollable laughter at a ridiculous situation.'),
    'lrv': ('A character looking reflective or vindicated.', 'Best used to express a sense of vindication after being proven right.'),
    'made': ('A character proudly showing off something they made.', 'Best used to boast about a creation, even if it is flawed or unimpressive.'),
    'mb': ('A character looking mind-blown.', 'Best used to express absolute astonishment at a new piece of information.'),
    'michael-scott': ('Michael Scott yelling "No, God, Please No!".', 'Best used to express extreme, dramatic rejection of an impending terrible event.'),
    'midwit': ('The IQ bell curve meme with a crying guy in the middle and happy guys on the ends.', 'Best used to show how beginners and experts often agree on a simple solution, while intermediate people overcomplicate it.'),
    'millers': ('Will Poulter in We\'re the Millers saying "You guys are getting paid?".', 'Best used when you realize others are receiving benefits or compensation for something you have been doing for free.'),
    'mini-keanu': ('A shrunken, awkward-looking Keanu Reeves standing still.', 'Best used to represent a child waiting to tell their mom they threw up, or feeling small and awkward in a situation.'),
    'mmm': ('A character looking thoughtful or savoring something.', 'Best used to express deep thought or appreciation for something satisfying.'),
    'money': ('Fry from Futurama yelling "Shut up and take my money!".', 'Best used to express an immediate, desperate desire to purchase an amazing new product or feature.'),
    'mordor': ('Boromir saying "One does not simply walk into Mordor".', 'Best used to explain that a task is significantly more difficult or complex than it initially appears.'),
    'morpheus': ('Morpheus from The Matrix saying "What if I told you...".', 'Best used to reveal a mind-blowing truth or correct a fundamental misunderstanding.'),
    'mouth': ('A character with an exaggerated or open mouth.', 'Best used to express shock, awe, or being left speechless.'),
    'mw': ('A character looking mischievous or wicked.', 'Best used to express a sneaky, malicious, or devious intent.'),
    'nails': ('A character biting their nails nervously.', 'Best used to express extreme anxiety or nervous anticipation.'),
    'nice': ('A character saying "Nice" or looking approving.', 'Best used to express approval, often for the number 69 or a perfectly executed action.'),
    'noah': ('A character looking like Noah or referencing a flood.', 'Best used to express the need to completely wipe out and restart a disastrous situation.'),
    'noidea': ('A dog in a chemistry lab saying "I have no idea what I\'m doing".', 'Best used when you are completely out of your depth but trying to look busy or competent.'),
    'ntot': ('A character looking thoughtful or pointing to their head.', 'Best used to share a clever, often flawed, life hack or workaround.'),
    'oag': ('Overly Attached Girlfriend staring intensely.', 'Best used to express creepy, obsessive, or boundary-crossing affection or dedication.'),
    'officespace': ('Bill Lumbergh saying "Yeah, that\'d be great".', 'Best used to make a highly passive-aggressive request or point out a failure to meet expectations.'),
    'older': ('A character looking significantly aged.', 'Best used to express feeling ancient or waiting an eternity for something to happen.'),
    'oprah': ('Oprah Winfrey yelling "You get a car! You get a car!".', 'Best used when distributing something abundantly and indiscriminately to everyone.'),
    'panik-kalm-panik': ('Meme Man experiencing Panik, then Kalm, then Panik again.', 'Best used to describe a rollercoaster situation where you encounter a problem, think you fixed it, and then realize it\'s actually worse.'),
    'patrick': ('Patrick Star suggesting "We should take X and push it somewhere else".', 'Best used to propose a ridiculously simple, physical solution to a complex, systemic problem.'),
    'perfection': ('Magneto saying "Perfection".', 'Best used to express absolute satisfaction with the final, flawless version of something.'),
    'persian': ('The Persian Cat Room Guardian.', 'Best used to express a sense of awkwardness or being out of place in a specific room or situation.'),
    'philosoraptor': ('A velociraptor stroking its chin in deep thought.', 'Best used to pose a paradoxical, absurd, or deeply philosophical question.'),
    'pigeon': ('An anime character pointing at a butterfly and asking "Is this a pigeon?".', 'Best used to show someone completely misidentifying or misunderstanding a very obvious concept.'),
    'pooh': ('Winnie the Pooh in a tuxedo (Tuxedo Pooh).', 'Best used to compare a normal, crude thing to a sophisticated, overly formal version of the same thing.'),
    'pool': ('A character lounging in a pool.', 'Best used to express extreme relaxation or ignoring responsibilities.'),
    'prop3': ('A character making a proposition or presenting an idea.', 'Best used to propose a new, often controversial, idea or solution.'),
    'ptj': ('A character looking pathetic or pitiful.', 'Best used to express feeling pathetic or asking for pity.'),
    'puffin': ('Unpopular Opinion Puffin.', 'Best used to share an opinion that goes against the general consensus of the community.'),
    'red': ('A character looking angry or red in the face.', 'Best used to express boiling, barely contained rage.'),
    'regret': ('A character looking deeply regretful.', 'Best used to express profound regret over a past action or decision.'),
    'remembers': ('Pepperidge Farm Remembers.', 'Best used to bring up a nostalgic past event or call out a hypocritical change in behavior over time.'),
    'reveal': ('A character pulling off a mask to reveal another face.', 'Best used to show the true, often disappointing, nature of a situation or technology.'),
    'right': ('A character looking right or pointing right.', 'Best used to indicate the correct path or agree strongly with a statement.'),
    'rollsafe': ('A man tapping his head knowingly (Roll Safe).', 'Best used to share a terrible, illogical life hack that technically avoids a problem by creating a worse one.'),
    'sad-biden': ('Joe Biden looking sad or disappointed.', 'Best used to express political or general disappointment and sadness.'),
    'sad-boehner': ('John Boehner looking sad or crying.', 'Best used to express dramatic, often political, sadness or defeat.'),
    'sad-bush': ('George W. Bush looking sad.', 'Best used to express a sense of failure or sadness.'),
    'sad-clinton': ('Bill or Hillary Clinton looking sad.', 'Best used to express disappointment or a somber realization.'),
    'sad-obama': ('Barack Obama looking sad or contemplative.', 'Best used to express a dignified, serious disappointment in a situation.'),
    'sadfrog': ('Pepe the Frog looking sad.', 'Best used to express genuine sadness, loneliness, or depression.'),
    'saltbae': ('Salt Bae elegantly dropping salt on meat.', 'Best used to show adding a final, unnecessary, but stylish flourish to a completed task.'),
    'same': ('A character agreeing or saying "Same".', 'Best used to express strong relatability or agreement with a statement.'),
    'sarcasticbear': ('A bear looking highly sarcastic.', 'Best used to deliver a biting, sarcastic response to a stupid question.'),
    'say': ('A character demanding someone to say something.', 'Best used to challenge someone to repeat a controversial statement.'),
    'sb': ('Scumbag Brain or Scumbag Steve.', 'Best used to describe how your own brain or a terrible person sabotages you at the worst possible moment.'),
    'scc': ('A character looking scared or shocked.', 'Best used to express sudden fear or shock at a revelation.'),
    'seagull': ('A seagull inhaling deeply and then screaming.', 'Best used to represent an overwhelming, unstoppable urge to loudly sing a specific lyric or yell a specific phrase.'),
    'sf': ('A character looking satisfied or smug.', 'Best used to express satisfaction with a job well done.'),
    'sk': ('Success Kid making a fist pump.', 'Best used to celebrate a small, everyday victory or stroke of good luck.'),
    'ski': ('The ski instructor from South Park saying "You\'re gonna have a bad time".', 'Best used to warn someone that their current course of action will inevitably lead to disaster.'),
    'slap': ('Batman slapping Robin.', 'Best used to violently interrupt someone who is saying something stupid or annoying.'),
    'snek': ('A snake looking cute or dangerous ("Don\'t tread on me").', 'Best used to express a desire to be left alone or a warning not to provoke.'),
    'soa': ('A character looking shocked or amazed.', 'Best used to express sudden realization or amazement.'),
    'sohappy': ('A character crying tears of joy.', 'Best used to express overwhelming happiness or relief.'),
    'sohot': ('Mugatu saying "X is so hot right now".', 'Best used to point out a trend, technology, or topic that is currently dominating the conversation.'),
    'soup-nazi': ('The Soup Nazi from Seinfeld saying "No soup for you!".', 'Best used to strictly and arbitrarily deny someone access to a resource or feature.'),
    'sparta': ('King Leonidas yelling "This is Sparta!".', 'Best used to express extreme, aggressive defiance or defense of a position.'),
    'spiderman': ('Two identical Spider-Men pointing at each other.', 'Best used to point out two people, things, or pieces of code that are hypocritically accusing each other of the same flaw.'),
    'spirit': ('A character showing spirit or enthusiasm.', 'Best used to express strong support or enthusiasm for a cause.'),
    'spongebob': ('Mocking SpongeBob with alternating uppercase and lowercase text.', 'Best used to mockingly repeat a stupid statement back to the person who said it.'),
    'ss': ('Scumbag Steve wearing his signature hat.', 'Best used to describe someone who acts incredibly selfishly, ungratefully, or unethically.'),
    'stew': ('A character looking at a stew or a chaotic mixture.', 'Best used to describe a messy, combined situation or a "spaghetti code" problem.'),
    'stonks': ('Meme Man standing in front of an upward stock graph saying "Stonks".', 'Best used to ironically celebrate a terrible financial decision or a completely illogical business strategy.'),
    'stop': ('A character holding up a hand to stop.', 'Best used to demand an immediate halt to an annoying or dangerous action.'),
    'stop-it': ('Michael Jordan saying "Stop it, get some help".', 'Best used to tell someone that their behavior is unacceptable and they need an intervention.'),
    'success': ('Success Kid making a fist pump.', 'Best used to celebrate a small, everyday victory or stroke of good luck.'),
    'tenguy': ('10 Guy looking incredibly stoned.', 'Best used to share a nonsensical, profound-sounding thought you had when you were extremely tired or high.'),
    'toohigh': ('Jimmy McMillan (The Rent Is Too Damn High).', 'Best used to complain that a specific metric, cost, or requirement is completely unreasonable.'),
    'touch': ('A character reaching out to touch something.', 'Best used to express a strong desire to interact with something forbidden.'),
    'tried': ('A character stating "At least you tried".', 'Best used to offer condescending comfort after a spectacular failure.'),
    'trump': ('Donald Trump making a specific expression or statement.', 'Best used to express a controversial, boastful, or specific political sentiment.'),
    'ugandanknuck': ('Ugandan Knuckles asking "Do you know the way?".', 'Best used to express a bizarre, collective obsession with finding a specific path or solution.'),
    'vince': ('Vince McMahon looking increasingly excited in different panels.', 'Best used to show a progression of features or events that get increasingly better and more mind-blowing.'),
    'wallet': ('Patrick Star\'s wallet interaction with Man Ray.', 'Best used to show a frustrating conversation where someone agrees with every logical step but refuses to accept the final, obvious conclusion.'),
    'waygd': ('A character asking "What are you gonna do?".', 'Best used to express defiance or a challenge to authority.'),
    'wddth': ('A character asking "Why did you do that?".', 'Best used to question a completely illogical or destructive action.'),
    'whatyear': ('Robin Williams in Jumanji asking "What year is it?".', 'Best used when waking up from a long nap or returning to a project after a long time and feeling completely disoriented.'),
    'winter': ('Ned Stark saying "Brace yourselves, X is coming".', 'Best used to warn others about an impending, inevitable influx of a specific annoying thing.'),
    'wishes': ('A character making a wish.', 'Best used to express a deep desire for a specific outcome.'),
    'wkh': ('A character looking knowledgeable or wise.', 'Best used to share a piece of profound or obscure wisdom.'),
    'woman-cat': ('A woman yelling and pointing at a confused white cat sitting at a dinner table.', 'Best used to show an irrational, emotional accusation directed at someone who is completely confused and innocent.'),
    'wonka': ('Willy Wonka leaning on his hand condescendingly.', 'Best used to patronize someone who thinks they are special or to sarcastically pretend to care about their opinion.'),
    'worst': ('A character stating something is the worst.', 'Best used to express extreme dissatisfaction with a situation or outcome.'),
    'xy': ('A character presenting two options, X and Y.', 'Best used to compare two distinct choices or situations.'),
    'yallgot': ('Tyrone Biggums scratching his neck ("Y\'all got any more of that X?").', 'Best used to express a desperate, addictive need for more of a specific resource, feature, or item.'),
    'yodawg': ('Xzibit smiling ("Yo Dawg, I heard you like X...").', 'Best used when putting a thing inside another thing of the same type (like running a VM inside a VM).'),
    'yuno': ('Y U NO guy looking frustrated with his hands out.', 'Best used to aggressively ask why someone isn\'t doing a very simple, obvious thing.'),
    'zero-wing': ('Cats from Zero Wing saying "All your base are belong to us".', 'Best used to announce a total takeover, victory, or a classic internet culture reference.')
}

with open(output_file, 'w') as f:
    f.write('# Meme Templates\n\n')
    
    for item in sorted(os.listdir(templates_dir)):
        item_path = os.path.join(templates_dir, item)
        if os.path.isdir(item_path) and not item.startswith('_'):
            config_path = os.path.join(item_path, 'config.yml')
            
            # Find image file
            image_file = None
            for file in os.listdir(item_path):
                if file.endswith(('.jpg', '.png', '.jpeg', '.gif')):
                    image_file = file
                    break
            
            if os.path.exists(config_path) and image_file:
                name = item
                source = ''
                
                # Parse manually to avoid yaml issues
                with open(config_path, 'r') as config_f:
                    for line in config_f:
                        line = line.strip()
                        if line.startswith('name:'):
                            name = line.split('name:', 1)[1].strip().strip("'\"")
                        elif line.startswith('source:'):
                            source = line.split('source:', 1)[1].strip().strip("'\"")
                
                # Get description and use case
                desc, use_case = meme_info.get(item, (
                    f'A classic meme template known as "{name}".',
                    f'Best used in situations that fit the general vibe of the "{name}" meme.'
                ))
                
                f.write(f'## {name}\n\n')
                f.write(f'**Folder:** `{item}`\n\n')
                f.write(f'**Description:** {desc}\n\n')
                f.write(f'**Use Case:** {use_case}\n\n')
                
                if source:
                    f.write(f'**Source:** <{source}>\n\n')
                
                image_path = os.path.join(item_path, image_file)
                f.write(f'![{name}]({image_path})\n\n')
                f.write('---\n\n')

print("Markdown file updated with descriptions and use cases!")
