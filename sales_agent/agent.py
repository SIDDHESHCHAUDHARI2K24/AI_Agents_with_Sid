import os, anthropic
import json, re
import resend

from tavily import TavilyClient
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
MAX_STEPS  = 5

tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

# Function Definition to research a company
def research_company(company_name: str) -> str:
    """
    Research a company and return the overview and recent news
    
    Args:
        company_name: The name of the company to research
    Returns:
        A string containing the overview and recent news of the company
    """
    
    results = tavily.search(query=f'{company_name} company overview recent news')
    snippets = [r['content'] for r in results.get('results', [])[:3]]
    if not snippets:
        return f'No research results found for {company_name}.'
    return '\n'.join(snippets)

# Tool allowlist — only these tools are permitted
MAX_TOOL_CALLS = {'research_company': 3}
call_tracker = {}
 
tools = [{
    'name': 'research_company',
    'description': 'Search the web for recent info about a company.',
    'input_schema': {
        'type': 'object',
        'properties': {'company_name': {'type': 'string'}},
        'required': ['company_name']
    }
}]
 
def run_agent(company: str, goal: str) -> str:
    if not company or not isinstance(company, str):
        return 'Error: Please provide a valid company name.'
    if not goal or not isinstance(goal, str):
        return 'Error: Please provide your sales goal.'
    company = company.strip()
    if any(c in company for c in ['<', '>', '{', '}']):
        return 'Error: invalid input characters.'
    call_tracker.clear()
    system = f'You are a sales research assistant. Goal: {goal}'
    messages = [{'role': 'user', 'content': f'Research {company} and give me a 3-bullet brief.'}]
    try:
        for _ in range(MAX_STEPS):
            response = client.messages.create(
                model='claude-sonnet-4-20250514', max_tokens=1000,
                system=system, tools=tools, messages=messages
            )
            if response.stop_reason == 'end_turn':
                return response.content[0].text
            tool_use = next((b for b in response.content if b.type == 'tool_use'), None)
            if not tool_use:
                return response.content[0].text
                            # Block any tool not in the allowlist
            if tool_use.name not in MAX_TOOL_CALLS:
                return f'Error: tool "{tool_use.name}" not permitted.'
            # Enforce per-tool call limit
            call_tracker[tool_use.name] = call_tracker.get(tool_use.name, 0) + 1
            if call_tracker[tool_use.name] > MAX_TOOL_CALLS[tool_use.name]:
                return f'Error: tool "{tool_use.name}" called too many times.'
            result = research_company(tool_use.input['company_name'])
            messages += [
                {'role': 'assistant', 'content': response.content},
                {'role': 'user', 'content': [{'type': 'tool_result',
                    'tool_use_id': tool_use.id, 'content': result}]}
            ]
        return 'Max steps reached.'
    except Exception as e:
        return f'Agent error: {str(e)}'

#print(run_agent('Stripe', 'I sell AI security tools to fintech startups'))
 
def sanitize(text: str) -> str:
    text = re.sub(r'[\w.-]+@[\w.-]+', '[EMAIL]', text)
    text = re.sub(r'sk-[a-zA-Z0-9]+', '[KEY]', text)
    return text[:2000]
 
def draft_email(company_name: str, research: str, goal: str) -> str:
    response = client.messages.create(
        model='claude-sonnet-4-20250514', max_tokens=500,
        system='You are an expert sales copywriter. Return ONLY valid JSON with no code fences.',
        messages=[{'role': 'user', 'content': (
            f'Write a cold email to {company_name}.\n'
            f'My goal: {goal}\n'
            f'Research: {sanitize(research)}\n\n'
            'Return JSON with exactly these keys: subject, body (3 sentences max). No markdown.'
        )}]
    )
    raw = response.content[0].text.strip()
    # Strip code fences if Claude adds them anyway
    return raw.removeprefix('```json').removeprefix('```').removesuffix('```').strip()

def send_resend_message(subject: str, body: str):
    api_key = (os.getenv('RESEND_API_KEY') or '').strip()
    if not api_key:
        raise ValueError('RESEND_API_KEY is not set or empty.')
    resend.api_key = api_key
    return resend.Emails.send({
        'from': 'onboarding@resend.dev',
        'to': '<Your Email Address with RESEND account>',
        'subject': subject,
        'text': body,
    })

def send_with_approval(company: str, goal: str):
    print(f'\nRunning agent for: {company}')
    research = run_agent(company, goal)
    print(f'\nResearch brief:\n{research}')
 
    email_raw = draft_email(company, research, goal)
    try:
        email = json.loads(email_raw)
        print(f'\nDraft email:')
        print(f'Subject: {email["subject"]}')
        print(f'Body: {email["body"]}')
    except Exception:
        print(f'\nRaw output: {email_raw}')
        return
 
    # Human gate — never skip this
    approved = input('\nSend this email? [y/n]: ')
    if approved.lower() != 'y':
        print('Action cancelled.')
        return
 
    try:
        send_resend_message(email['subject'], email['body'])
        print('Email sent!')
    except Exception as e:
        print(f'Send error: {e}')

def streamlit_ui():
    import streamlit as st
    st.title('Sales Prospecting Agent')
    st.caption('Powered by Claude + Tavily · Secured by Zetra')

    st.session_state.setdefault('prospect_research', None)
    st.session_state.setdefault('prospect_email', None)
    st.session_state.setdefault('prospect_email_raw', None)

    company = st.text_input('Company name', placeholder='e.g. Stripe')
    goal = st.text_area('Your sales goal',
        placeholder='e.g. I sell AI security tools to fintech startups')

    c1, c2 = st.columns(2)
    with c1:
        run_clicked = st.button('Run Agent')
    with c2:
        if st.button('Clear draft'):
            st.session_state.prospect_research = None
            st.session_state.prospect_email = None
            st.session_state.prospect_email_raw = None
            st.rerun()

    if run_clicked:
        if not company or not goal:
            st.warning('Please fill in both fields.')
        else:
            with st.spinner('Researching company...'):
                st.session_state.prospect_research = run_agent(company, goal)
            with st.spinner('Drafting email...'):
                email_raw = draft_email(company, st.session_state.prospect_research, goal)
            try:
                st.session_state.prospect_email = json.loads(email_raw)
                st.session_state.prospect_email_raw = None
            except json.JSONDecodeError:
                st.session_state.prospect_email = None
                st.session_state.prospect_email_raw = email_raw

    research = st.session_state.prospect_research
    if research is not None:
        st.markdown('### Research Brief')
        st.write(research)

        email = st.session_state.prospect_email
        if email is not None:
            st.markdown('### Draft Email')
            st.markdown(f'**Subject:** {email["subject"]}')
            st.markdown(f'**Body:** {email["body"]}')
            if st.button('Approve and Send'):
                try:
                    send_resend_message(email['subject'], email['body'])
                    st.success('Email sent!')
                except Exception as e:
                    st.error(f'Send error: {e}')
        elif st.session_state.prospect_email_raw is not None:
            st.markdown('### Output')
            st.text(st.session_state.prospect_email_raw)
 
if __name__ == '__main__':
    streamlit_ui()


