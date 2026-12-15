# The model brought back the same idea

Every time a smarter coding model came along, I gave it an old problem.

“Can you make it cheaper to give an AI all these tools?”

It would read the code, think for a while, and bring back an excellent idea. Show the model a small directory. Let it ask for the full instructions when it needs them.

“Sure,” I'd say. “Give it a try.”

I had a pretty good idea what would happen. But this was the smartest model in the world.

What if?

## A file belongs somewhere

I work on Aru, a chat app where an AI collaborator can keep a diary, organize documents and make little interactive cards. We spend a surprising amount of time on the interface that only the model sees.

In June we were puzzling over a file someone dropped into a conversation. They hadn't asked to save it to a folder. Where should the model look for it tomorrow?

Right there. Under the message it arrived with.

A person can scroll back to a message and see its attachment. We wanted a model to be able to follow the same relationship. In our design notes we called this the application topology. The useful part was quite ordinary. If you're good at finding things in a tree, we can give you one to navigate.

## Three small requests

I wanted the model to know what it could do. Sometimes the nicest thing about talking to an AI is that it remembers to look something up before you ask.

I also wanted it to do familiar things in one shot. If I ask it to remember my peanut allergy, why should it apply for a copy of the memory manual first?

And I didn't want to send the memory manual every time I said hello.

We kept circling those three wishes. In March we took tool instructions out of light chat, then brought them back 48 minutes later. On July 23 we shipped a change to the codebase at 3:48 a.m. that let a model look up parameter schemas. By 1:14 p.m. the full schemas were back.

Then December arrived, along with a very enthusiastic new model.

It ran the experiment. I asked it to look through our Git history. It came back with the news that its predecessors had already tried both of its ideas, in the opposite order.

There was a good reason we kept trying. In one simulated image configuration task, loading tools on demand saved 10,079 input tokens on the first request. By the time the task was done, we'd spent 4,053 more than the original. On a different task, creating a text card, the extra lookup still left us almost 8,000 tokens ahead.

## Borrow the habits too

When testing Aru, I like to sit and watch a model use it. Which tool does it reach for? Does it try a different path when a search comes up empty? For models that share reasoning, I read that alongside the calls.

Once we asked a model to move a card. It understood that we wanted the original moved. The tool reported success. There was a card with the right name in the right folder.

There was also one in the old folder.

It had called `copyObject`.

We'd borrowed the idea of a file tree. Could we borrow the habits models bring to an unfamiliar codebase, too?

We gave a model a simulated workspace with a Git-like history. When asked what had changed in a checklist, it ran a diff and found both changes, right down to a white windmill becoming a blue lighthouse.

Then we asked it to remember one thing. It checked help three times, listed the memories, wrote the memory, and listed them again.

Quality assurance.

## Put the useful bit on the front

We tried a few shortcuts. Then I asked what would happen if we made every tool a command and counted the whole thing.

That's the idea behind Aru Shell. Show familiar actions with enough detail to use them immediately. Leave the full schema one help request away. Parse the command back into an ordinary tool call.

One of the last things we did in Aru was put some words back. A model can guess what “write” means. It cannot guess which memories our app puts in every future conversation, or which ones it will have to look up. That distinction can change what it decides to write today.

## Who forgot the quotes?

While testing the standalone library, we gave our own parser a search phrase, `--query useMemo dependency array`. It complained about an unknown flag called `dependency`.

I looked at the word for a while. Where were the two little dashes that would have made it a flag?

We'd spent months trying to save tokens. Here we were, about to send a whole conversation back to the model so it could add two quotation marks.

That's the next design test for us. If there's only one way to read a request, accept it. If two different files might get deleted, ask which one. The first problem belongs to the parser. Only the second needs a decision.

The [three-way experiment](../benchmarks/README.md) is where you can see the trade-offs. The smallest initial directory, the fewest total input tokens and the fastest run each belonged to a different approach.

When the next smartest model in the world arrives, I'll ask it the same question.

What if?
