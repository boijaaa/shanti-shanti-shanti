fn residual(f:&mut Out,row:&str,w:&Mat,sensory:A,last:usize) {
    for (mode,skip) in [("all",false),("before",true)] {
        let mut v=*w;
        if skip {
            for i in 0..6 {for j in 0..6 {if i!=j {v[i][j]-=(sensory[i]*sensory[j]) as i16;}}}
        }
        let end=settle(&v,sensory,6);
        assert_eq!(settle(&v,sensory.map(|z|-z),6),reverse(end));
        let mut ord=String::new();
        let mut final_code="******".to_string();
        let mut t='-';
        let (mut fixed,mut rr,mut repair,mut rt,mut same)=(false,false,false,false,false);
        if let End::Fixed(b)=end {
            fixed=true;
            ord=rank(b).unwrap_or_default();
            final_code=encode(b);
            t=top(b).map_or('-',|i|ALT[i] as char);
            rt=t!='-';
            rr=!ord.is_empty();repair=rr;
            same= !b.contains(&0);
            for j in 0..6 {
                let masked=settle(&v,sensory,j);
                rr &=masked==end;
                rt &=matches!(masked,End::Fixed(y) if top(y)==top(b));
                let mut y=b;
                y[j]*= -1;
                let after=settle(&v,y,6);
                repair &=after==end;
                same &=masked==end && after==end;
            }
        }
        let seen=if last<4 {ALT[last] as char} else {'-'};
        writeln!(f,"{row},{mode},{seen},{},{},{},{},{},{},{},{},{},{},{},{}",
            encode(sensory),sensory.iter().filter(|&&x|x!=0).count(),fixed as u8,final_code,ord,t,
            (seen==t && t!='-') as u8,rr as u8,rt as u8,repair as u8,(repair&&rr) as u8,same as u8).unwrap();
    }
}
